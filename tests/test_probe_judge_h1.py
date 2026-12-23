"""The probe's judgment under H1's driver: gate 9, containment, held on
canned results built here, so none starts the game.

Here: each step and keyword format 5 adds, judged by ``evaluate`` on a
canned copy of a bench case, held and failed (``NewStepTests``); each
containment trip and the failure it makes (``TripTests``); gate 9's three
clauses, its tally and its closing line (``GateNineTests``); a record's
``plan`` and ``containment`` (``RecordTests``); a ``Follow``'s trace
held as chance, since its rows carry the site's roundoff
(``EntitySampleTraceTests``); and the bench's planned batches, none
standing a player beside a case that stands none (``DryRunTests``).

Beneath them, the one reading of a copy's end sweep gate 9 is
built on: ``swept.fresh`` is what the sweep found that no step keyed, and
the driver keys the entity a ``Spawn`` makes and nothing riding it, so a
rider the scenario made is tallied there beside what arrived.
:func:`probe_machines.arrived` takes those riders back out, and only what
it leaves is held to ``plan.leaves``.

Beside it, :func:`probe_machines.protocol_steps` over format 5's steps and
keywords, held to the op each compiles to and to the fields the driver's
``check`` asks of it: a default the step's JSON leaves out is written
wherever the driver's op requires the field (``hurt``'s ``by``), and a
committed step is written as it was.

And :data:`probe_machines.BENCH_PINS`, what ``bench.clock_wait`` and
``bench.biome_box`` claim that no step asks -- an ``AwaitClock``'s
measures and a second fill's ``set: 0`` -- judged in every copy of each
and of its twin."""

from __future__ import annotations

import importlib
import os
import sys
import unittest
from unittest import mock

from heaton_voxel.craft.build.machines.scenario import (
    ENTITY_OPS, AwaitClock, Biome, Case, Discard, Effect, Entities, Expect, Follow, Grow,
    Holds, Hurt, Lying, Place, Plan, Present, Raid, Read, Ride, Scenario, SetTime, Snapshot,
    Spawn, Stand, Still, Structure, Unchanged, UseItem, Wait, WaitUntil, Wake)
from heaton_voxel.nbt import NBTError

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_TOOLS = os.path.join(_ROOT, "tools")


def _load(name: str):
    # The tools import their siblings by bare name, as they do when run as
    # scripts; tools/ is on the path only for that.
    sys.path.insert(0, _TOOLS)
    try:
        return importlib.import_module(name)
    finally:
        sys.path.remove(_TOOLS)


pm = _load("probe_machines")

#: A chicken jockey stated whole: a chicken carrying a baby zombie, which
#: carries a spider in turn, so a rider of a rider is counted too.
JOCKEY = ('{id:"chicken",Passengers:[{id:"zombie",IsBaby:1b,PersistenceRequired:1b,'
          'Passengers:[{id:"spider",PersistenceRequired:1b}]}]}')


def _scenario(*steps) -> Scenario:
    return Scenario("containment", list(steps) + [Wait(5)], plan=Plan())


def _swept(fresh, keyed=None) -> dict:
    return {"keyed": dict(keyed or {}), "fresh": dict(fresh), "alive": 0}


class SpawnedRiderTests(unittest.TestCase):
    """A spawn's riders, by type, as the driver leaves them unkeyed."""

    def test_a_spawns_riders_at_any_depth_count_times_over(self):
        scenario = _scenario(Spawn("jockey", (1, 1, 1), JOCKEY, count=2))
        self.assertEqual(pm.spawned_riders(scenario),
                         {"minecraft:zombie": 2, "minecraft:spider": 2})

    def test_a_spawn_with_no_passengers_makes_no_rider(self):
        scenario = _scenario(Spawn("pig", (1, 1, 1), '{id:"pig"}', count=3))
        self.assertEqual(pm.spawned_riders(scenario), {})

    def test_the_riders_of_every_spawn_add_up(self):
        scenario = _scenario(
            Spawn("one", (1, 1, 1), '{id:"pig",Passengers:[{id:"zombie"}]}'),
            Spawn("two", (2, 1, 1), '{id:"horse",Passengers:[{id:"zombie"},{id:"skeleton"}]}'))
        self.assertEqual(pm.spawned_riders(scenario),
                         {"minecraft:zombie": 2, "minecraft:skeleton": 1})


class ArrivedTests(unittest.TestCase):
    """What gate 9 reads ``left: <type>`` from: ``swept.fresh`` less the
    riders the scenario's own spawns made."""

    def test_a_mounted_spawns_own_riders_are_not_an_arrival(self):
        # The bug the reading answers: the sweep found the jockey's chicken
        # keyed and its two riders fresh, and nothing arrived.
        scenario = _scenario(Spawn("jockey", (1, 1, 1), JOCKEY))
        swept = _swept({"minecraft:spider": 1, "minecraft:zombie": 1},
                       keyed={"minecraft:chicken": 1})
        self.assertEqual(pm.arrived(scenario, swept, "copy 0"), {})

    def test_what_arrived_beside_a_rider_is_still_an_arrival(self):
        scenario = _scenario(Spawn("jockey", (1, 1, 1), JOCKEY))
        swept = _swept({"minecraft:zombie": 3, "minecraft:spider": 1, "minecraft:item": 2})
        self.assertEqual(pm.arrived(scenario, swept, "copy 0"),
                         {"minecraft:item": 2, "minecraft:zombie": 2})

    def test_a_rider_that_went_makes_no_room_for_another_type(self):
        # The spider died before the sweep: nothing goes below 0, and the
        # zombie it carried for no one does not hide the creeper.
        scenario = _scenario(Spawn("jockey", (1, 1, 1), JOCKEY))
        swept = _swept({"minecraft:creeper": 1})
        self.assertEqual(pm.arrived(scenario, swept, "copy 0"), {"minecraft:creeper": 1})

    def test_with_no_spawn_everything_fresh_arrived(self):
        scenario = _scenario()
        swept = _swept({"minecraft:zombie": 1, "minecraft:arrow": 4})
        self.assertEqual(pm.arrived(scenario, swept, "copy 0"),
                         {"minecraft:arrow": 4, "minecraft:zombie": 1})

    def test_an_empty_sweep_arrived_nothing(self):
        scenario = _scenario(Spawn("jockey", (1, 1, 1), JOCKEY))
        self.assertEqual(pm.arrived(scenario, _swept({}), "copy 0"), {})

    def test_a_sweep_without_fresh_or_with_a_bad_count_is_the_harness_fault(self):
        scenario = _scenario()
        for swept in (None, {"keyed": {}, "alive": 0}, _swept({"minecraft:pig": 0}),
                      _swept({"minecraft:pig": True}), _swept({"minecraft:pig": 1.0}),
                      {"keyed": {}, "fresh": ["minecraft:pig"], "alive": 0}):
            with self.subTest(swept=swept):
                with self.assertRaisesRegex(ValueError, "copy 7 recorded"):
                    pm.arrived(scenario, swept, "copy 7")


#: A box every box step below names, and the layout size it lies in.
LOW, HIGH = (0, 0, 0), (2, 2, 2)
BOX = [0, 0, 0, 2, 2, 2]
SIZE = (3, 3, 3)


def _compiled(*steps, plan=None, size=SIZE):
    return pm.protocol_steps(Scenario("compiled", list(steps), plan=plan or Plan(reach=4)),
                             size=size)


def _bench_java() -> str:
    with open(os.path.join(_TOOLS, "gametest", "Bench.java"), encoding="utf-8") as handle:
        return handle.read()


class ProtocolStepsTests(unittest.TestCase):
    """Format 5's steps as the driver is handed them (DESIGN 2.4)."""

    def test_a_hurt_always_writes_by_which_the_drivers_hurt_requires(self):
        # The step's JSON leaves out by at its default, "player"; the
        # driver's check reads it as a required string.
        self.assertIn('String by = string(step, "by");', _bench_java())
        self.assertNotIn("by", Hurt("minecraft:cow", LOW, HIGH, 2).to_json()[1])
        steps = _compiled(Stand((1, 0, 1)), Wake(),
                          Hurt("minecraft:cow", LOW, HIGH, 2),
                          Hurt("minecraft:cow", LOW, HIGH, 1.5, by="fall"))
        self.assertEqual(steps[2], {"op": "hurt", "type": "minecraft:cow", "in": BOX,
                                    "amount": 2, "by": "player"})
        self.assertEqual(steps[3]["by"], "fall")

    def test_a_spawn_writes_its_whole_type_and_every_flag(self):
        steps = _compiled(Wake(), Spawn("cow", (1, 0, 1), '{id:"cow"}'),
                          Spawn("herd", (1, 0, 1), '{id:"pig"}', count=3, free_will=False,
                                finalize=True, rebase={"time": ["Brain.x"]}))
        self.assertEqual(steps[1], {"op": "spawn", "name": "cow", "type": "minecraft:cow",
                                    "at": [1, 0, 1], "nbt": '{id:"minecraft:cow"}',
                                    "count": 1, "free_will": True, "finalize": False})
        self.assertEqual(steps[2]["count"], 3)
        self.assertIs(steps[2]["free_will"], False)
        self.assertIs(steps[2]["finalize"], True)
        self.assertEqual(steps[2]["rebase"], {"time": ["Brain.x"]})

    def test_a_spawns_riders_reach_the_driver_whole(self):
        nbt = pm.protocol_steps(Scenario("riders", [Wake(), Spawn(
            "jockey", (1, 0, 1), '{id:"chicken",Passengers:[{id:"zombie"}]}')]))[1]["nbt"]
        self.assertIn('"minecraft:zombie"', nbt)
        self.assertNotIn('id:"zombie"', nbt)

    def test_present_at_once_is_a_count_and_with_a_window_counts_from_the_step(self):
        steps = _compiled(Wake(), Present("cow", LOW, HIGH, count=1),
                          Present("#minecraft:skeletons", LOW, HIGH, {"resting": True},
                                  at_least=1, at_most=4, within=40, name="seen"))
        self.assertEqual(steps[1], {"op": "count", "name": "_present_1",
                                    "label": "_present_1",
                                    "entities": {"type": "minecraft:cow", "in": BOX}})
        self.assertEqual(steps[2], {
            "op": "wait_until", "label": "seen",
            "entities": {"type": "#minecraft:skeletons", "in": BOX,
                         "where": {"resting": True}, "at_least": 1, "at_most": 4},
            "timeout": 40, "window": "step"})

    def test_entities_is_a_count_under_its_name_and_refuses_what_count_cannot_read(self):
        self.assertEqual(_compiled(Wake(), Entities("all", "*", LOW, HIGH))[1],
                         {"op": "count", "name": "all", "label": "all",
                          "entities": {"type": "*", "in": BOX}})
        for asked in ({"nbt": ("Health",)}, {"brain": ("minecraft:home",)}):
            with self.subTest(asked=asked):
                with self.assertRaisesRegex(NBTError, "the driver's count reads neither"):
                    _compiled(Wake(), Entities("all", "*", LOW, HIGH, **asked))

    def test_follow_is_an_entity_sample_its_moved_judged_here(self):
        self.assertEqual(
            _compiled(Wake(), Spawn("cow", (1, 0, 1), '{id:"cow"}'),
                      Follow("walk", "spawned:cow", 5, 40, moved=True,
                             brain=("minecraft:walk_target",), flags=("panic",)))[2],
            {"op": "sample", "name": "walk", "entity": "spawned:cow", "every": 5,
             "ticks": 40, "brain": ["minecraft:walk_target"], "flags": ["panic"]})

    def test_the_player_steps(self):
        steps = _compiled(Stand((1, 0, 1)), Wake(), UseItem((1, 0, 1), "minecraft:stick"),
                          UseItem((1, 0, 1), "minecraft:bone_meal", face="up"),
                          Effect("minecraft:speed", 20), Raid((1, 0, 1)),
                          Read("me", player=True))
        self.assertEqual(steps[0], {"op": "player", "at": [1, 0, 1]})
        self.assertEqual(steps[2], {"op": "use_item", "at": [1, 0, 1],
                                    "item": "minecraft:stick"})
        self.assertEqual(steps[3]["face"], "up")
        self.assertEqual(steps[4], {"op": "effect", "id": "minecraft:speed", "ticks": 20,
                                    "amplifier": 0})
        self.assertEqual(steps[5], {"op": "raid", "at": [1, 0, 1]})
        self.assertEqual(steps[6], {"op": "record", "label": "me", "name": "me",
                                    "player": True})

    def test_ride_discard_and_place(self):
        steps = _compiled(Stand((1, 0, 1)), Wake(), Spawn("horse", (1, 0, 1), '{id:"horse"}'),
                          Ride("spawned:horse"), Discard("minecraft:horse", LOW, HIGH),
                          Place((1, 1, 1), "minecraft:stone"))
        self.assertEqual(steps[3], {"op": "ride", "key": "spawned:horse"})
        self.assertEqual(steps[4], {"op": "discard", "type": "minecraft:horse", "in": BOX})
        self.assertEqual(steps[5], {"op": "place", "at": [1, 1, 1],
                                    "state": "minecraft:stone"})

    def test_a_biome_fills_its_box_or_the_layouts_own(self):
        steps = _compiled(Biome("minecraft:desert", (0, 0, 0), (1, 1, 1)),
                          Biome("minecraft:plains"), Wake(), size=(4, 2, 5))
        self.assertEqual(steps[0], {"op": "biome", "biome": "minecraft:desert",
                                    "in": [0, 0, 0, 1, 1, 1]})
        self.assertEqual(steps[1]["in"], [0, 0, 0, 3, 1, 4])
        with self.assertRaisesRegex(NBTError, "no layout size was given"):
            _compiled(Biome("minecraft:plains"), Wake(), size=None)

    def test_a_structure(self):
        self.assertEqual(
            _compiled(Structure("minecraft:village_plains", LOW, HIGH), Wake())[0],
            {"op": "structure", "id": "minecraft:village_plains", "in": BOX})

    def test_await_clock_waits_on_the_clock_counted_from_the_step(self):
        steps = _compiled(SetTime(12000), Wake(), AwaitClock(13000, 2000),
                          AwaitClock(14000, 100, name="dusk"))
        self.assertEqual(steps[2], {"op": "wait_until", "label": "_clock_2",
                                    "clock": {"at_least": 13000}, "timeout": 2000,
                                    "window": "step"})
        self.assertEqual(steps[3]["label"], "dusk")

    def test_a_read_names_its_one_read_and_never_its_expect(self):
        steps = _compiled(Wake(), Read("water", (1, 0, 1), fluid=True,
                                       expect={"amount": 8}),
                          Read("list", (1, 0, 1), mobs="monster"),
                          Read("here", (1, 0, 1), biome=True), Read("raid", (1, 0, 1), raid=True))
        self.assertEqual(steps[1], {"op": "record", "label": "water", "name": "water",
                                    "fluid": True, "at": [1, 0, 1]})
        self.assertEqual(steps[2]["mobs"], "monster")
        self.assertIs(steps[3]["biome"], True)
        self.assertIs(steps[4]["raid"], True)

    def test_the_new_keywords(self):
        cart = "placed:1,0,1:minecraft:chest_minecart"
        steps = _compiled(
            Snapshot("plain"), Snapshot("all", entities=True),
            Snapshot("read", entities=True, nbt=("Health",), brain=("minecraft:home",)),
            Wake(),
            Unchanged("read", entities=True), Unchanged("plain"),
            Holds(None, "minecraft:stick", 2, entity=cart),
            Holds(None, None, at_most=3, entity=cart, within=5),
            Holds((1, 0, 1), "minecraft:stick", at_least=1, within=10, since="step"),
            Lying(LOW, HIGH, None, at_least=1, at_most=2, within=10),
            Expect((1, 0, 1), block="minecraft:stone", within=4, since="step"),
            WaitUntil((1, 0, 1), {"powered": "true"}, timeout=4, name="up", since="step"),
            Still(timeout=10, entities=("minecraft:cow",)),
            Grow(LOW, HIGH, 40, until=((1, 1, 1), "minecraft:nether_wart", {"age": "3"})))
        self.assertEqual(steps[1]["entities"], True)
        self.assertEqual(steps[2]["entities"], {"nbt": ["Health"], "brain": ["minecraft:home"]})
        self.assertEqual(steps[4], {"op": "snapshot", "name": "_unchanged_4",
                                    "entities": {"nbt": ["Health"],
                                                 "brain": ["minecraft:home"]}})
        self.assertEqual(steps[5], {"op": "snapshot", "name": "_unchanged_5"})
        self.assertEqual(steps[6], {"op": "record", "label": "_holds_6", "entity": cart})
        self.assertEqual(steps[7], {"op": "wait_until", "label": "_holds_7", "entity": cart,
                                    "holds": {"item": None, "at_most": 3}, "timeout": 5})
        self.assertEqual(steps[8]["holds"], {"item": "minecraft:stick", "at_least": 1})
        self.assertEqual(steps[8]["window"], "step")
        self.assertEqual(steps[9]["loose"], {"item": None, "at_least": 1, "at_most": 2})
        self.assertNotIn("window", steps[9])
        self.assertEqual(steps[10]["window"], "step")
        self.assertEqual(steps[11]["window"], "step")
        self.assertEqual(steps[12]["entities"], ["minecraft:cow"])
        self.assertEqual(steps[13]["until"], {"at": [1, 1, 1], "block": "minecraft:nether_wart",
                                              "props": {"age": "3"}})

    def test_an_unchanged_of_entities_needs_a_snapshot_that_took_them(self):
        # The scenario refuses it as it is made; the compile, which reads
        # the snapshot's asks, would refuse it too.
        with self.assertRaisesRegex(NBTError, "which took none"):
            pm.protocol_steps(Scenario("plain", [Snapshot("s"), Wake(),
                                                 Unchanged("s", entities=True)]))

    def test_a_committed_steps_defaults_write_no_new_field(self):
        steps = _compiled(
            Snapshot("s"), Wake(), Expect((1, 0, 1), block="minecraft:stone", within=4),
            Holds((1, 0, 1), "minecraft:stick", 2, within=4),
            Lying(LOW, HIGH, "minecraft:stick", 1, within=4), Still(timeout=4),
            Grow(LOW, HIGH, 40, until=((1, 1, 1), "minecraft:sugar_cane")),
            Unchanged("s", block_entities=True), plan=Plan())
        self.assertEqual(steps, [
            {"op": "snapshot", "name": "s"}, {"op": "wake", "settle": 20},
            {"op": "wait_until", "label": "_expect_2", "at": [1, 0, 1],
             "block": "minecraft:stone", "timeout": 4},
            {"op": "wait_until", "label": "_holds_3", "at": [1, 0, 1],
             "holds": {"item": "minecraft:stick", "count": 2}, "timeout": 4},
            {"op": "wait_until", "label": "_lying_4", "from": [0, 0, 0], "to": [2, 2, 2],
             "loose": {"item": "minecraft:stick", "count": 1}, "timeout": 4},
            {"op": "still", "label": "_still_5", "timeout": 4},
            {"op": "random_tick", "from": [0, 0, 0], "to": [2, 2, 2], "ticks": 40,
             "until": {"at": [1, 1, 1], "block": "minecraft:sugar_cane"}},
            {"op": "snapshot", "name": "_unchanged_7"}])

    def test_every_compiled_entity_op_is_one_the_scenario_derives_entities_from(self):
        # A step the driver holds to "entities": true is one ENTITY_OPS names,
        # so the scenario that compiles it says entities, as the driver will
        # ask; and a plain scenario compiles to none of them.
        scenario = Scenario("entities", [
            Stand((1, 0, 1)), Wake(), Spawn("cow", (1, 0, 1), '{id:"cow"}'),
            Present("cow", LOW, HIGH, count=1), Follow("walk", "spawned:cow", 5, 10),
            Hurt("minecraft:cow", LOW, HIGH, 1), Discard("minecraft:cow", LOW, HIGH)],
            plan=Plan(reach=4))
        self.assertTrue(scenario.entities)
        compiled = pm.protocol_steps(scenario)
        needing = [step for step in compiled if step["op"] in ENTITY_OPS and (
            not ENTITY_OPS[step["op"]] or ENTITY_OPS[step["op"]] & set(step))]
        self.assertEqual([step["op"] for step in needing],
                         ["player", "spawn", "count", "sample", "hurt", "discard"])
        plain = Scenario("plain", [Wake(), Expect((1, 0, 1), block="minecraft:stone")])
        self.assertFalse(plain.entities)
        self.assertFalse([step for step in pm.protocol_steps(plain)
                          if step["op"] in ENTITY_OPS and (
                              not ENTITY_OPS[step["op"]] or ENTITY_OPS[step["op"]] & set(step))])


class BatchEnvironmentTests(unittest.TestCase):
    """What ``plan_launch`` hands the harness of a scenario's plan: the
    overworld as no dimension (``CopiesCase`` refuses it named), every batch
    one environment and one dimension, and every batch id but the bench's
    own in the overworld given to ``game_harness.run(environments=)`` by its
    environment's name (``pack_environments`` refuses a batch of
    ``night_spawn`` or ``ticking`` nobody defined). Planned from the bench's
    own lamp line, rebuilt under other plans; no game is started."""

    DATA_VERSION = 5141

    @classmethod
    def setUpClass(cls):
        cls.gh = pm.game_harness
        cls.bench = [case for case in pm.self_tests(cls.DATA_VERSION,
                                                    rules={"bench.lamp_line"})][:3]

    @staticmethod
    def _under(case, **given):
        from heaton_voxel.craft.build.machines.scenario import Case
        plan = Plan(**given)
        tag = "_".join(value.replace("minecraft:", "") for value in given.values())
        return Case(f"{case.rule}.{tag}", case.family, case.facing, case.mirrored,
                    case.pin, case.layout, case.placed,
                    Scenario(case.local.name, case.local.steps, plan=plan),
                    Scenario(case.scenario.name, case.scenario.steps, plan=plan),
                    case.expect)

    def _plan(self, cases):
        return pm.plan_launch(cases, 1, repeats=5, reach=None)

    def test_the_overworld_is_the_first_dimension(self):
        from heaton_voxel.craft.build.machines.scenario import DIMENSIONS
        self.assertEqual(DIMENSIONS[0], pm.OVERWORLD)
        self.assertEqual(self.gh.OVERWORLD, pm.OVERWORLD)

    def test_the_benchs_own_cases_are_planned_as_they_were(self):
        tests, plan = self._plan(self.bench)
        self.assertEqual(plan["environments"], {})
        for test in tests:
            self.assertIsNone(test.dimension)
            self.assertRegex(test.environment, r"^heaton_voxel:bench_\d+$")
            self.assertEqual(test.instance(),
                             self.gh.token_instance(test.id, test.environment))

    def test_an_overworld_named_outright_is_no_dimension(self):
        one, two, three = self.bench
        cases = [one, self._under(two, environment="ticking",
                                  dimension="minecraft:overworld"),
                 self._under(three, environment="night_spawn",
                             dimension="minecraft:the_nether")]
        tests, plan = self._plan(cases)
        by_id = {test.id: test for test in tests}
        self.assertIsNone(by_id[cases[0].id].dimension)
        self.assertIsNone(by_id[cases[1].id].dimension)
        self.assertNotIn("dimension", by_id[cases[1].id].instance())
        nether = by_id[cases[2].id]
        self.assertEqual(nether.dimension, "minecraft:the_nether")
        self.assertEqual(nether.instance()["dimension"], "minecraft:the_nether")

    def test_every_batch_is_one_environment_and_one_dimension_and_named_for_it(self):
        one, two, three = self.bench
        cases = [one, self._under(two, environment="ticking"),
                 self._under(three, dimension="minecraft:the_end"), two,
                 self._under(one, environment="night_spawn",
                             dimension="minecraft:the_nether")]
        tests, plan = self._plan(cases)
        by_id = {test.id: test for test in tests}
        for environment, ids in plan["batches"].items():
            kinds = {(cases_by.scenario.plan.environment, cases_by.scenario.plan.dimension)
                     for cases_by in cases if cases_by.id in ids}
            self.assertEqual(len(kinds), 1, environment)
        self.assertEqual(by_id[one.id].environment, by_id[two.id].environment)
        self.assertRegex(by_id[one.id].environment, r"^heaton_voxel:bench_\d+$")
        self.assertRegex(by_id[cases[1].id].environment, r"^heaton_voxel:ticking_\d+$")
        self.assertRegex(by_id[cases[2].id].environment,
                         r"^heaton_voxel:bench_the_end_\d+$")
        self.assertRegex(by_id[cases[4].id].environment,
                         r"^heaton_voxel:night_spawn_the_nether_\d+$")
        self.assertEqual(plan["environments"], {
            by_id[cases[1].id].environment: "ticking",
            by_id[cases[2].id].environment: "bench",
            by_id[cases[4].id].environment: "night_spawn"})

    def test_the_harness_defines_each_batch_as_its_environment(self):
        one, two, _ = self.bench
        cases = [one, self._under(two, environment="ticking")]
        tests, plan = self._plan(cases)
        ticking = plan["cases"][cases[1].id].environment
        with self.assertRaisesRegex(ValueError, "nobody defined it"):
            self.gh.pack_environments(tests)
        definitions = self.gh.pack_environments(tests, plan["environments"])
        self.assertEqual(definitions[ticking], self.gh.named_environment("ticking"))
        bench = plan["cases"][one.id].environment
        self.assertEqual(definitions[bench], self.gh.environment_definition())

    def test_a_launch_hands_its_environments_to_the_harness(self):
        from types import SimpleNamespace
        from unittest import mock

        class Stop(Exception):
            pass

        asked = []

        def run(tests, version, **given):
            asked.append(given)
            raise Stop

        args = SimpleNamespace(version="26.4.1", heap=None)
        one, two, _ = self.bench
        for cases, named in (([one, two], False),
                             ([one, self._under(two, environment="ticking")], True)):
            plans = [self._plan(cases)]
            with mock.patch.object(pm.game_harness, "run", run), \
                    mock.patch("builtins.print"), self.assertRaises(Stop):
                pm.run_launches(cases, args, {}, None, launches=1, repeats=5,
                                classes=None, seams=pm.SEAMS, keep=False, plans=plans)
            if named:
                self.assertEqual(asked[-1]["environments"], plans[0][1]["environments"])
            else:
                self.assertNotIn("environments", asked[-1])



class EnvironmentGateTests(unittest.TestCase):
    """Gate 1 holds a result to its case's own environment and dimension,
    read as the driver records them: a rule only where it stands off the
    game's default (``environment()`` in ``tools/gametest/Bench.java``), so
    a rule an environment sets to the game's default is absent from the
    record, and present there is a fault."""

    gh = pm.game_harness

    def recorded(self, name, *, clock=None):
        # What the driver writes of an environment that took: each rule
        # off its default at its text, and the clock and the weather.
        rules, pinned, weather = self.gh.ENVIRONMENTS[name]
        values = {rule: str(value).lower() if isinstance(value, bool) else str(value)
                  for rule, value in rules.items()
                  if value != self.gh.RULE_DEFAULTS.get(rule)}
        return {"rules": values, "clock": pinned if clock is None else clock,
                "raining": weather != "clear", "thundering": weather == "thunder"}

    def result(self, name, dimension=pm.OVERWORLD, **given):
        return {"id": "m0", "run": 1, "mode": "copies", "dimension": dimension,
                "environment": self.recorded(name, **given)}

    def test_every_environment_reads_as_the_driver_records_it(self):
        for name in self.gh.ENVIRONMENTS:
            with self.subTest(environment=name):
                self.assertEqual(pm.environment_faults(self.result(name), name), [])

    def test_a_rule_at_the_games_default_is_absent_from_the_record(self):
        for name, rules in (("night_spawn", ("minecraft:spawn_mobs",
                                             "minecraft:spawn_monsters")),
                            ("noon_spawn", ("minecraft:spawn_mobs",
                                            "minecraft:spawn_monsters")),
                            ("turning", ("minecraft:advance_time",)),
                            ("ticking", ("minecraft:random_tick_speed",))):
            result = self.result(name)
            for rule in rules:
                with self.subTest(environment=name, rule=rule):
                    self.assertNotIn(rule, result["environment"]["rules"])
                    present = dict(result["environment"]["rules"])
                    present[rule] = str(self.gh.RULE_DEFAULTS[rule]).lower()
                    found = pm.environment_faults(
                        dict(result, environment=dict(result["environment"],
                                                      rules=present)), name)
                    self.assertEqual(len(found), 1, found)
                    self.assertIn(rule, found[0])
                    self.assertIn("never records", found[0])

    def test_a_bench_result_is_no_other_environments_and_the_reverse(self):
        bench = self.result("bench")
        found = pm.environment_faults(bench, "night_spawn")
        # Its two spawning rules recorded off the default, and its clock.
        self.assertEqual(len(found), 3, found)
        self.assertTrue(all("night_spawn" in fault for fault in found), found)
        found = pm.environment_faults(self.result("ticking"))
        self.assertEqual(len(found), 1, found)
        self.assertIn("random_tick_speed stood at None", found[0])
        found = pm.environment_faults(self.result("no_conversion"))
        self.assertEqual(found, [])  # a rule the bench leaves alone is not asked
        found = pm.environment_faults(bench, "no_conversion")
        self.assertEqual(len(found), 1, found)
        self.assertIn("water_source_conversion stood at None", found[0])

    def test_a_running_clock_is_held_to_at_least_its_start(self):
        self.assertEqual(pm.environment_faults(self.result("turning", clock=12007),
                                               "turning"), [])
        found = pm.environment_faults(self.result("turning", clock=11999), "turning")
        self.assertEqual(len(found), 1, found)
        self.assertIn("starts it at 12000 and lets it run", found[0])
        found = pm.environment_faults(self.result("night_spawn", clock=18001),
                                      "night_spawn")
        self.assertEqual(len(found), 1, found)
        self.assertIn("pins it at 18000", found[0])
        for clock in (None, True, "12000"):
            with self.subTest(clock=clock):
                result = self.result("turning")
                result["environment"]["clock"] = clock
                self.assertEqual(len(pm.environment_faults(result, "turning")), 1)

    def test_the_dimension_is_the_cases(self):
        # The driver records the overworld's clock in any dimension
        # (Level.getOverworldClockTime), so a nether result's clock is held
        # to the environment's pin as an overworld result's is.
        nether = "minecraft:the_nether"
        self.assertEqual(pm.environment_faults(self.result("bench", nether), "bench",
                                               nether), [])
        found = pm.environment_faults(self.result("bench"), "bench", nether)
        self.assertEqual(len(found), 1, found)
        self.assertIn("not minecraft:the_nether", found[0])

    def test_an_environment_it_does_not_hold_is_a_fault_by_name(self):
        found = pm.environment_faults(self.result("bench"), "thunderstorm")
        self.assertEqual(len(found), 1, found)
        self.assertIn("'thunderstorm'", found[0])



def _escape_copy(escaped=None, events=(), keys=("spawned:cart", "spawned:cart/1")):
    """A planned copy as the driver writes one: its keys, its sweep, and
    what escaped, the guard's entries with an ``escaped`` event each."""
    copy = {"events": [{"tick": 0, "op": "spawn", "name": "cart",
                        "keys": ["spawned:cart"], "riders": ["spawned:cart/1"]}]
            + list(events),
            "keys": {key: "00000000-0000-0000-0000-00000000000%d" % i
                     for i, key in enumerate(keys)},
            "swept": {"keyed": {}, "fresh": {}, "alive": 0}}
    if escaped is not None:
        copy["escaped"] = list(escaped)
    return copy


def _taken(key, cell, tick, riding=None):
    entry = {"key": key, "cell": list(cell), "tick": tick}
    if riding is not None:
        entry["riding"] = riding
    return entry, dict(entry, op="escaped")


class EscapesTests(unittest.TestCase):
    """What escaped is read from ``escaped`` and its events, never from
    ``swept``, which counts only what the end sweep discarded inside the
    claim."""

    def test_a_cart_the_guard_took_is_in_neither_keyed_nor_fresh(self):
        # s2b_escape#1, as the driver recorded it: the cart and its pig
        # taken at tick 13, and a sweep that found nothing.
        cart, cart_event = _taken("spawned:cart", (1, 0, 5), 13)
        pig, pig_event = _taken("spawned:cart/1", (1, 1, 5), 13)
        copy = _escape_copy([cart, pig], [cart_event, pig_event])
        self.assertEqual(copy["swept"], {"keyed": {}, "fresh": {}, "alive": 0})
        self.assertEqual(pm.escapes(copy, "copy 0"),
                         {"spawned:cart": 13, "spawned:cart/1": 13})
        self.assertEqual(pm.arrived(_scenario(), copy["swept"], "copy 0"), {})

    def test_what_the_end_sweep_listed_has_no_tick_and_no_event(self):
        cart, cart_event = _taken("spawned:cart", (1, 0, 5), 13)
        late = {"key": "spawned:cart/1", "cell": [9, 0, 9]}
        self.assertEqual(pm.escapes(_escape_copy([cart, late], [cart_event]), "copy 0"),
                         {"spawned:cart": 13, "spawned:cart/1": None})

    def test_a_keyed_rider_its_vehicle_took_out_names_it(self):
        cart, cart_event = _taken("spawned:cart", (1, 0, 5), 13)
        pig, pig_event = _taken("spawned:cart/1", (1, 1, 4), 13, riding="spawned:cart")
        self.assertEqual(pm.escapes(_escape_copy([cart, pig], [cart_event, pig_event]),
                                    "copy 0"),
                         {"spawned:cart": 13, "spawned:cart/1": 13})

    def test_a_copy_that_escaped_nothing(self):
        self.assertEqual(pm.escapes(_escape_copy([]), "copy 0"), {})
        self.assertEqual(pm.escapes(_escape_copy(None), "copy 0"), {})

    def test_the_two_records_disagreeing_is_the_harness_fault(self):
        cart, cart_event = _taken("spawned:cart", (1, 0, 5), 13)
        pig, pig_event = _taken("spawned:cart/1", (1, 1, 4), 13, riding="spawned:cart")
        late = {"key": "spawned:cart/1", "cell": [9, 0, 9]}
        bad = {
            "an entry with no event": _escape_copy([cart]),
            "an event with no entry": _escape_copy([], [cart_event]),
            "an event at another tick": _escape_copy([cart], [dict(cart_event, tick=14)]),
            "an end-sweep entry with an event": _escape_copy(
                [{"key": "spawned:cart", "cell": [1, 0, 5]}], [cart_event]),
            "a key listed twice": _escape_copy([cart, dict(cart, tick=20)],
                                               [cart_event, dict(cart_event, tick=20)]),
            "a key it never keyed": _escape_copy([cart], [cart_event], keys=("other",)),
            "the guard after the sweep": _escape_copy([late, cart], [cart_event]),
            "a rider whose vehicle was not taken": _escape_copy([pig], [pig_event]),
            "riding with no tick": _escape_copy(
                [{"key": "spawned:cart", "cell": [1, 0, 5], "riding": "spawned:cart/1"}]),
            "a cell of two": _escape_copy([dict(cart, cell=[1, 0])],
                                          [dict(cart_event, cell=[1, 0])]),
            "a tick that is no whole number": _escape_copy(
                [dict(cart, tick=True)], [dict(cart_event, tick=True)]),
            "a field it does not write": _escape_copy([dict(cart, type="minecart")],
                                                      [cart_event]),
        }
        bad["a list that is no list"] = dict(_escape_copy(), escaped={"spawned:cart": 13})
        for what, copy in bad.items():
            with self.subTest(what):
                with self.assertRaisesRegex(ValueError, "copy 3 "):
                    pm.escapes(copy, "copy 3")


def _awaited(clock_fields=None, **fields) -> dict:
    """A copies result as the driver writes it, but for its copies, with an
    ``await`` of ``fields`` over a placement at tick 40."""
    awaited = {"chunks": 4, "ticks": 40, "seconds": 0.0, **(clock_fields or {}), **fields}
    return {"id": "turns", "run": 2, "mode": "copies", "faults": [], "await": awaited}


class AwaitTests(unittest.TestCase):
    """A ``clock`` case's ``await`` counts its seconds from its turn and
    keeps the whole wait beside them (DESIGN D15)."""

    TURN = {"turn_waited": 38, "start_seconds": 41.5}

    def test_a_clock_case_records_its_turn_and_its_whole_wait(self):
        result = _awaited(self.TURN)
        self.assertEqual(pm.await_faults(result, True), [])
        # Run 2 and up of the smoke: ready as the turn came, so 0.0 from it.
        self.assertEqual(pm.awaited_seconds(result), 41.5)
        self.assertEqual(pm.await_faults(_awaited(self.TURN, turn_waited=40), True), [])

    def test_a_case_that_reads_no_clock_takes_no_turn(self):
        plain = _awaited(seconds=2.25)
        self.assertEqual(pm.await_faults(plain, False), [])
        self.assertEqual(pm.awaited_seconds(plain), 2.25)
        faults = pm.await_faults(_awaited(self.TURN), False)
        self.assertEqual(len(faults), 1)
        self.assertIn("turn_waited, start_seconds", faults[0])
        self.assertIn("takes no turn", faults[0])

    def test_a_clock_case_that_records_no_turn_is_the_drivers_fault(self):
        for missing in ("turn_waited", "start_seconds"):
            with self.subTest(missing):
                fields = {k: v for k, v in self.TURN.items() if k != missing}
                faults = pm.await_faults(_awaited(fields), True)
                self.assertEqual(len(faults), 1)
                self.assertIn(f"records no {missing}", faults[0])
                self.assertTrue(faults[0].startswith("turns#2: "))

    def test_the_turns_fields_are_held_to_each_other(self):
        bad = {
            "a turn taken after placement": ({"turn_waited": 41}, "after it was placed"),
            "a turn that is no tick": ({"turn_waited": 1.5}, "no tick"),
            "a boolean turn": ({"turn_waited": True}, "no tick"),
            "more seconds from the turn than in all": ({"seconds": 50.0},
                                                       "more than the 41.5 s"),
            "seconds that are no count": ({"start_seconds": "41"}, "count of seconds"),
            "a negative wait": ({"seconds": -0.5}, "count of seconds"),
        }
        for what, (fields, words) in bad.items():
            with self.subTest(what):
                faults = pm.await_faults(_awaited(self.TURN, **fields), True)
                self.assertEqual(len(faults), 1, faults)
                self.assertIn(words, faults[0])

    def test_a_faulted_or_other_result_is_not_read_here(self):
        self.assertEqual(pm.await_faults(dict(_awaited(), faults=["await: 3 of 4 chunks "
                                                                   "not ready"]), True), [])
        self.assertEqual(pm.await_faults(dict(_awaited(), mode="calibrate"), True), [])
        bare = {"id": "x", "run": 1, "mode": "copies", "faults": []}
        # A plain case with no await has nothing to judge (the bench's
        # canned results carry none); a clock case's turn must show.
        self.assertEqual(pm.await_faults(bare, False), [])
        self.assertEqual(pm.await_faults(bare, True),
                         ["x#1: the result records no await, and the case reads the clock"])
        self.assertEqual(pm.await_faults(dict(bare, **{"await": [40]}), False),
                         ["x#1: the result's await is [40], no record of one"])


class StillEntitiesTests(unittest.TestCase):
    """A :class:`Still` naming entities reads ``entities_moving``, which the
    driver's ``stillEntities`` records; a plain one reads only its pistons
    and ticks, as before."""

    def _judge(self, step, payload, tick=4, last=2):
        measures, failures = {}, []
        pm._judge_still(step, {"since": last, **payload}, tick, last, 3, "still #3",
                        "bench.still_entities", measures, failures)
        return measures, failures

    def test_a_still_over_carts_holds_once_they_rest(self):
        step = Still(timeout=600, name="cart", entities=("minecraft:minecart",))
        measures, failures = self._judge(step, {"satisfied": 90, "moving": 0, "pending": 0,
                                                "entities_moving": 0})
        self.assertEqual((measures, failures), ({"cart": 88}, []))

    def test_a_still_over_carts_that_never_rest_names_them(self):
        step = Still(timeout=600, name="cart", entities=("minecraft:minecart",))
        measures, failures = self._judge(step, {"satisfied": None, "moving": 0,
                                                "pending": 0, "entities_moving": 1})
        self.assertEqual(measures, {"cart": None})
        (failure,) = failures
        self.assertEqual(failure.tick, 603)
        self.assertIn("1 moving entities", failure.found)
        self.assertIn("minecraft:minecart in its claim", failure.asked)

    def test_a_plain_still_reads_no_entities_and_says_what_it_said(self):
        step = Still(timeout=40, name="blocks")
        _, failures = self._judge(step, {"satisfied": None, "moving": 2, "pending": 1})
        (failure,) = failures
        self.assertEqual((failure.asked, failure.found),
                         ("the box still within 40 ticks",
                          "2 moving pistons and 1 scheduled ticks"))

    def test_an_entities_count_missing_or_moving_when_satisfied_is_the_drivers(self):
        step = Still(timeout=600, entities=("minecraft:minecart",))
        bad = {
            "no count": {"satisfied": None, "moving": 0, "pending": 0},
            "a count that is no count": {"satisfied": None, "moving": 0, "pending": 0,
                                         "entities_moving": -1},
            "satisfied with one moving": {"satisfied": 90, "moving": 0, "pending": 0,
                                          "entities_moving": 1},
        }
        for what, payload in bad.items():
            with self.subTest(what):
                with self.assertRaises(ValueError):
                    self._judge(step, payload)


def _java_method(source: str, signature: str) -> str:
    """The text of the one method of Bench.java that starts at
    ``signature``, to the closing brace at its own indent."""
    start = source.index(signature)
    indent = source[source.rindex("\n", 0, start) + 1:start]
    return source[start:source.index("\n" + indent + "}\n", start)]


def _tnt_copy(label, at, uuid, *, x, z) -> dict:
    """One copy of the TNT self-tests as the driver writes it: the events
    ``discard``, ``fuse_guard`` and ``tnt_duplication`` make, a snapshot
    holding the primed charge, and every field that differs from copy to
    copy by design -- label, place, hash, the keys bound to the level's
    UUIDs, the sweep, each detail -- taken from the arguments."""
    detail = {"pos": [str(x), "1.0", str(z)], "motion": ["0.01", "0.0", "-0.01"],
              "on_ground": True, "uuid": uuid}
    tnt = {"key": None, "type": "minecraft:tnt", "cell": [2, 1, 2], "resting": True,
           "vehicle": None, "detail": detail}
    return {
        "label": label, "at": list(at), "reference": list(at), "hash": hash(label) & 0xffff,
        "set_order": [[0, 1, 0]], "occupied_before": 0,
        "events": [
            {"tick": 0, "op": "use", "at": [2, 1, 1]},
            {"tick": 0, "op": "wait_until", "label": "primed", "asks": "entities", "since": 0,
             "window_from": "step", "timeout": 5, "expires": 5, "satisfied": 1, "count": 1,
             "by_type": {"minecraft:tnt": 1}, "keys": [], "considered": 1,
             "detail": {"clock": 6000, "game_time": 1234 + len(label)}},
            {"tick": 11, "op": "discard", "type": "minecraft:tnt", "count": 1,
             "by_type": {"minecraft:tnt": 1}, "keys": []},
            {"tick": 11, "op": "count", "name": "_present_5", "label": "_present_5",
             "count": 0, "by_type": {}, "keys": [], "considered": 0},
            {"tick": 71, "op": "fuse_guard", "cell": [2, 1, 2], "fuse": 10},
        ],
        "snapshots": {"primed": {"tick": 1, "palette": ["minecraft:air", "minecraft:lever"],
                                 "cells": [0, 1, 0], "block_entities": {},
                                 "entities": [tnt]}},
        "samples": {},
        "keys": {"spawned:charge": uuid},
        "swept": {"keyed": {}, "fresh": {}, "alive": 0, "swept_tnt": 0},
    }


class TntOneTraceTests(unittest.TestCase):
    """``discard``, ``fuse_guard`` and ``tnt_duplication`` are held to one
    trace (``deterministic_required`` is true of each: they spawn nothing,
    ask no range and run in no chance environment), so nothing in a trace
    may differ from copy to copy by design. Protocol 2's ``count`` and
    ``discard`` events name what they found by type and key, never by
    UUID; the ``uuids`` lists are protocol 1's (``spawn_abs`` and
    ``describeAbs``, the seeded runs'), which never reach
    :func:`probe_machines.normalize`; a snapshot entity's UUID is in its
    ``detail``, and the keys a copy bound to UUIDs are the copy's, not its
    trace's. So ``normalize`` drops no ``uuids`` field, and keeps one an
    event carries outside ``detail``: a driver that wrote identity there
    would split the copies, and a case held to one trace would fail by
    it rather than pass with it hidden."""

    def test_copies_differing_only_by_design_leave_one_trace(self):
        one = _tnt_copy("a", (0, 64, 0), "00000000-0000-0000-0000-000000000001", x=2.51, z=2.49)
        two = _tnt_copy("bb", (40, 64, 8), "00000000-0000-0000-0000-000000000002", x=2.47, z=2.5)
        self.assertNotEqual(one, two)
        traces = [pm.normalize(copy) for copy in (one, two)]
        self.assertEqual(traces[0], traces[1])
        self.assertEqual(pm.trace_digest(traces[0]), pm.trace_digest(traces[1]))
        self.assertNotIn("uuid", pm._canonical_json(traces[0]))
        self.assertNotIn("game_time", pm._canonical_json(traces[0]))

    def test_an_event_naming_a_uuid_outside_its_detail_splits_the_copies(self):
        copies = [_tnt_copy(label, (0, 64, 0), uuid, x=2.5, z=2.5)
                  for label, uuid in (("a", "u-1"), ("b", "u-2"))]
        for copy in copies:
            copy["events"][3]["uuids"] = [copy["keys"]["spawned:charge"]]
        self.assertNotEqual(*(pm.normalize(copy) for copy in copies))

    def test_the_drivers_protocol_2_counts_and_discards_write_no_uuid(self):
        source = _bench_java()
        for signature in ("static void describe(Copy copy,",
                          "void describeConsidered(Copy copy,",
                          "void count(JsonObject step, long now)",
                          "void discard(JsonObject step, long now)",
                          "void fuseGuard(boolean again)"):
            with self.subTest(signature):
                self.assertNotIn("uuid", _java_method(source, signature).lower())

    def test_a_snapshot_entitys_uuid_is_written_in_its_detail_alone(self):
        body = _java_method(_bench_java(), "JsonArray entityList(Copy copy,")
        self.assertEqual(body.count("getUUID()"), 1)
        self.assertIn('detail.addProperty("uuid", entity.getUUID().toString());', body)
        self.assertIn('json.add("detail", detail);', body)


def _unplanned_copy(*events, snapshots=None, samples=None, **fields) -> dict:
    """One copy as the driver writes it for a case naming no plan field,
    with ``events`` and whatever ``fields`` add."""
    copy = {"label": "a", "at": [0, 0, 0], "reference": [0, 0, 0], "hash": 0,
            "set_order": [], "occupied_before": 0,
            "events": [{"tick": tick, "op": op, **payload} for tick, op, payload in events],
            "snapshots": dict(snapshots or {}), "samples": dict(samples or {})}
    copy.update(fields)
    return copy


def _bench_builds() -> list:
    """``(rule, scenario)`` for every case of ``tools/bench_cases.py``,
    held or not."""
    cases = _load("bench_cases")
    got = []

    def plain(rule, layout, scenario, *, expect, frames):
        got.append((rule, scenario))
        return rule

    cases.builds(4903, plain)
    cases.held_builds(4903, plain)
    return got


class UnplannedMarksTests(unittest.TestCase):
    """Gate 9's second clause: what a copy of a case naming no plan field
    must not carry. A new op is one the driver's ``needsEntities`` lists or
    a plan field gates, and only that: ``place``, ``biome`` and a
    ``record`` of a fluid or a biome are guarded by their own op's ``case``
    (DESIGN 1.1), and a case with no plan field may name them."""

    def test_a_committed_copy_carries_nothing(self):
        copy = _unplanned_copy(
            (0, "wake", {"immediate": [], "settle": [], "pending": 0}),
            (20, "use", {"at": [0, 1, 1], "done": True, "found": "minecraft:lever"}),
            (20, "drop", {"at": [1, 2, 1], "entity": "minecraft:iron_ingot", "count": 1}),
            (22, "wait_until", {"at": [5, 1, 2], "since": 20, "satisfied": 22,
                                "window_from": "step", "timeout": 5, "expires": 25}),
            snapshots={"_placed": {"tick": 0, "entities": [{"id": "minecraft:item_frame"}]}},
            samples={"lamp": {"every": 1, "cells": [], "palette": [], "rows": []}})
        self.assertEqual(pm.unplanned_marks(copy), [])

    def test_place_biome_and_a_record_of_a_fluid_or_a_biome_are_no_new_op(self):
        copy = _unplanned_copy(
            (0, "place", {"at": [2, 1, 1], "state": "minecraft:water", "done": True}),
            (0, "biome", {"biome": "minecraft:plains", "from": [0, 0, 0], "to": [4, 4, 4]}),
            (1, "record", {"name": "head", "fluid": True, "at": [2, 1, 1],
                           "id": "minecraft:water", "amount": 8, "source": True}),
            (1, "record", {"name": "here", "biome": True, "at": [2, 1, 1],
                           "id": "minecraft:plains"}),
            (2, "still", {"since": 0, "satisfied": 2, "moving": 0, "pending": 0}))
        self.assertEqual(pm.unplanned_marks(copy), [])

    def test_the_unplanned_bench_cases_compile_to_no_mark(self):
        # bench.place, place_fluid, biome and env_no_conversion and their
        # twins hand the driver no plan field and name place, biome and a
        # record of a fluid or a biome: each step as its event, keywords
        # and all, carries nothing the clause reads.
        named = set()
        for rule, scenario in _bench_builds():
            if pm.driver_plan(scenario):
                continue
            steps = pm.protocol_steps(scenario, (8, 8, 8))
            named |= {(rule, step["op"]) for step in steps}
            copy = _unplanned_copy(*((0, step["op"], {k: v for k, v in step.items()
                                                       if k != "op"}) for step in steps))
            with self.subTest(rule):
                self.assertEqual(pm.unplanned_marks(copy), [])
        for rule, op in (("bench.place", "place"), ("bench.place_twin", "place"),
                         ("bench.place_fluid", "record"), ("bench.biome", "biome"),
                         ("bench.env_no_conversion", "place"),
                         ("bench.env_no_conversion_twin", "record")):
            with self.subTest(rule=rule, op=op):
                self.assertIn((rule, op), named)

    def test_every_op_needs_entities_gates_outright_is_a_new_op(self):
        for op in sorted(pm.UNPLANNED_EVENT_OPS):
            with self.subTest(op):
                self.assertEqual(pm.unplanned_marks(_unplanned_copy((3, op, {}))),
                                 [f"event {op}"])
        self.assertEqual(pm.UNPLANNED_EVENT_OPS,
                         {op for op, keywords in ENTITY_OPS.items() if not keywords}
                         | {"escaped", "fuse_guard"})
        for op in ("place", "biome", "structure", "record", "still", "wait_until"):
            with self.subTest(op):
                self.assertNotIn(op, pm.UNPLANNED_EVENT_OPS)

    def test_the_outright_ops_are_the_drivers(self):
        body = _java_method(_bench_java(), "static String needsEntities(JsonObject step, "
                                           "String op)")
        line = next(line for line in body.splitlines() if '"count"' in line)
        listed = set(line.split("case", 1)[1].split("->", 1)[0].replace('"', "")
                     .replace(" ", "").split(","))
        self.assertEqual(listed | {"escaped", "fuse_guard"}, pm.UNPLANNED_EVENT_OPS)

    def test_a_keyword_op_counts_only_where_its_keyword_asked_it(self):
        cases = {
            "record of an entity": ("record", {"label": "x", "entity": "spawned:cow"}),
            "wait_until an entity": ("wait_until", {"entity": "spawned:cow", "since": 0}),
            "wait_until entities": ("wait_until", {"asks": "entities", "since": 0}),
            "wait_until the clock": ("wait_until", {"asks": "clock", "since": 0}),
            "watch entities": ("watch", {"since": 0, "unbound": "spawned:cow"}),
            "watch the clock": ("watch", {"since": 0, "clock": 13000, "game_time": 40}),
            "still over entities": ("still", {"since": 0, "satisfied": 4, "moving": 0,
                                              "pending": 0, "entities_moving": 0}),
        }
        for what, (op, payload) in cases.items():
            with self.subTest(what):
                self.assertEqual(pm.unplanned_marks(_unplanned_copy((4, op, payload))),
                                 [f"event {op}"])

    def test_keys_swept_escaped_detail_and_entity_reads_are_marks(self):
        copy = _unplanned_copy(
            (0, "use", {"at": [0, 1, 1], "done": True, "detail": {"clock": 6000}}),
            (2, "spawn", {"keys": ["spawned:cow"]}),
            (3, "spawn", {"keys": ["spawned:pig"]}),
            snapshots={"_placed": {"tick": 0}, "later": {"tick": 9, "entities": []}},
            samples={"cow": {"entity": "spawned:cow", "rows": []}},
            keys={}, swept={"keyed": {}, "fresh": {}, "alive": 0}, escaped=[])
        self.assertEqual(pm.unplanned_marks(copy),
                         ["keys", "swept", "escaped", "detail", "event spawn",
                          "snapshot of entities", "entity sample"])


LAMP_ON = "minecraft:redstone_lamp[lit=true]"
LAMP_OFF = "minecraft:redstone_lamp[lit=false]"
PLAINS = "minecraft:plains"


def _clock_event(label, tick, within, satisfied, clock, *, window="step"):
    """An ``AwaitClock``'s ``wait_until`` as the driver writes it."""
    return {"tick": tick, "op": "wait_until", "label": label, "asks": "clock", "since": 0,
            "window_from": window, "timeout": within, "expires": tick + within,
            "satisfied": satisfied, "clock": clock, "game_time": 40 + tick}


def _clock_copy(*, at_start=None, dusk=6000, lit=True):
    """A copy of ``bench.clock_wait`` from its step 0 at tick 0: the wait
    for 18000 at tick 0 met at ``at_start`` (None: not), the second at
    ``dusk`` (None: run out at 6200), and the lamp read after it."""
    start_clock = 18000 if at_start is not None else 12000
    end = 6200 if dusk is None else dusk
    return {"events": [
        {"tick": 0, "op": "time", "set": 12000},
        _clock_event("at_start", 0, 0, at_start, start_clock),
        _clock_event("dusk", 0, 6200, dusk, 12000 if dusk is None else max(18000, 12000 + dusk)),
        {"tick": end, "op": "record", "label": "lit", "state": LAMP_ON if lit else LAMP_OFF},
    ], "snapshots": {}, "samples": {}}


def _biome_event(tick, biome, filled):
    """A biome fill's event as the driver writes it: ``set`` alone, the
    same at every site."""
    return {"tick": tick, "op": "biome", "biome": biome, "set": filled}


def _read_event(tick, name, biome):
    return {"tick": tick, "op": "record", "label": name, "name": name, "biome": biome}


def _box_copy(*, first=1024, second=0, second_biome=PLAINS):
    """A copy of ``bench.biome_box``: its two fills, each followed by its
    two reads, each reading the biome its fill laid. Every read asks
    plains, so a second fill of another biome fails its reads too."""
    return {"events": [
        _biome_event(0, PLAINS, first),
        _read_event(0, "low_end", PLAINS), _read_event(0, "high_end", PLAINS),
        _biome_event(0, second_biome, second),
        _read_event(0, "low_again", second_biome), _read_event(0, "high_again", second_biome),
    ], "snapshots": {}, "samples": {}}


class BiomeTraceTests(unittest.TestCase):
    """A biome fill is cut into chunk-column pieces, and how many moves with
    where a copy's box falls against chunk borders, while ``set`` is counted
    per block and is the same at every site (``FillBiomeCommand``, javap
    26.4). The pilot's ``P-bench`` kept 5 copies of ``bench.biome`` setting
    32 in 2, 1, 1, 2 and 2 pieces, and of ``bench.biome_box`` setting 39690
    then 0 in 20, 25, 25, 20 and 20, with ``pieces`` beside ``set``: both
    came out "varies". The driver writes ``set`` alone now; a ``detail`` is
    no place for it, since gate 9 holds a case naming no plan field to
    carrying none."""

    def test_copies_of_a_fill_leave_one_trace(self):
        copies = [{"events": [_biome_event(0, PLAINS, 32), _read_event(0, "biome", PLAINS)],
                   "snapshots": {}, "samples": {}} for _ in range(5)]
        self.assertEqual(len({pm.trace_digest(pm.normalize(copy)) for copy in copies}), 1)

    def test_a_piece_count_beside_set_would_split_them(self):
        """What the driver wrote before: kept, so the copies differ."""
        copies = [{"events": [dict(_biome_event(0, PLAINS, 32), pieces=pieces)],
                   "snapshots": {}, "samples": {}} for pieces in (1, 2)]
        self.assertNotEqual(*(pm.normalize(copy) for copy in copies))

    def test_a_piece_count_under_detail_is_a_rule_two_fault(self):
        """The other way out, which the pilot's follow-up tried: gate 9
        refuses a detail on a case naming no plan field."""
        case = _bench("bench.biome")
        self.assertFalse(pm.driver_plan(case.scenario))
        copy = _copy((0, "biome", {"biome": PLAINS, "set": 32, "detail": {"pieces": 2}}))
        found = pm.containment_faults(case, copy, (), "copy a")
        self.assertEqual(len(found), 1, found)
        self.assertIn("rule 2", found[0])
        clean = _copy((0, "biome", {"biome": PLAINS, "set": 32}))
        self.assertEqual(pm.containment_faults(case, clean, (), "copy a"), [])


class EntitySampleTraceTests(unittest.TestCase):
    """An entity sample's rows are kept in the trace as the driver wrote
    them, and the driver writes a position as ``Double.toString`` of the
    absolute coordinate less the copy's origin, so its last digits are the
    roundoff of the site: the pilot's ``P-bench`` kept
    ``bench.entity_sample``'s cart at ``4.422887713722957`` in one copy and
    ``4.422887713724776`` in four. So a scenario holding a ``Follow`` is one
    whose trace is chance (``trace_by_chance``), its verdict held by gate 5
    and its trace not, while nothing about it is on ``by_chance_plan``."""

    @staticmethod
    def copy(x, label="a"):
        rows = [[0, 1, 1, 1, "1.5", "1.0", "1.5", "0.0"],
                [5, 4, 1, 1, x, "1.0", "1.5", "0.0"]]
        return _copy(PRESS, label=label,
                     samples={"ride": {"entity": CART, "every": 5, "rows": rows}})

    @staticmethod
    def record(case, verdict, trace) -> dict:
        return {"pin": "p", "facing": "south", "mirrored": False, "scenario": "s",
                "placed": "q", "rule": case.rule, "scenario_name": case.scenario.name,
                "verdict": verdict, "trace": trace}

    def test_copies_differing_in_roundoff_alone_leave_two_traces(self):
        traces = {pm.trace_digest(pm.normalize(self.copy(x)))
                  for x in ("4.422887713722957", "4.422887713724776")}
        self.assertEqual(len(traces), 2)

    def test_a_follow_makes_the_trace_chance_and_nothing_else(self):
        for rule in ("bench.entity_sample", "bench.entity_sample_twin", "bench.brain_read"):
            with self.subTest(rule):
                case = _bench(rule)
                self.assertTrue(any(isinstance(step, Follow) for step in case.scenario.steps))
                self.assertTrue(pm.trace_by_chance(case))
                self.assertFalse(pm.deterministic_required(case))
        self.assertFalse(pm.by_chance_plan(_bench("bench.entity_sample").scenario))
        followless = Scenario("bare", [Wake(), Wait(5)])
        self.assertFalse(pm.by_chance_plan(followless))

    def test_gate_5_holds_its_verdict_and_not_its_trace(self):
        case = _bench("bench.entity_sample")
        committed = {"game": "26.4.1", "cases": [self.record(case, "pass", "a" * 64)]}
        moved = self.record(case, "pass", None)
        self.assertEqual(pm.same_case_faults([moved], committed, "26.4.1", cases=[case]), [])
        self.assertEqual(len(pm.same_case_faults([moved], committed, "26.4.1")), 1)
        failed = self.record(case, "fail", None)
        (fault,) = pm.same_case_faults([failed], committed, "26.4.1", cases=[case])
        self.assertIn("bench.entity_sample", fault)


class BenchPinTests(unittest.TestCase):
    """:data:`probe_machines.BENCH_PINS`: what ``bench.clock_wait`` and
    ``bench.biome_box`` claim that no step of theirs asks -- an
    ``AwaitClock`` is never an assertion, and a ``Biome`` asks nothing of
    its ``set`` -- judged in every copy of the case and of its twin, on
    canned copies; no game is started."""

    DATA_VERSION = 5141
    RULES = {"bench.clock_wait", "bench.clock_wait_twin", "bench.biome_box",
             "bench.biome_box_twin"}

    @classmethod
    def setUpClass(cls):
        cls.cases = {case.rule: case for case in pm.self_tests(cls.DATA_VERSION,
                                                               rules=cls.RULES)}

    def test_every_pin_names_a_bench_case_its_measure_and_its_biome_step(self):
        self.assertEqual(set(self.cases), self.RULES)
        self.assertEqual(pm.pin_faults(list(self.cases.values())), [])

    def test_a_pin_naming_nothing_its_case_has_is_a_fault(self):
        pins = {"bench.clock_wait": {"measures": {"noon": 0, "dusk": -1}},
                "bench.biome_box": {"sets": {1: 0, 3: True}},
                "bench.nowhere": {}}
        with mock.patch.dict(pm.BENCH_PINS, pins, clear=True):
            faults = pm.pin_faults(list(self.cases.values()))
        self.assertIn("bench.nowhere: pinned, and no case is the rule", faults)
        for rule in ("bench.clock_wait", "bench.clock_wait_twin"):
            self.assertIn(f"{rule}: pins measure 'noon', which its scenario does not "
                          f"name", faults)
            self.assertIn(f"{rule}: pins measure 'dusk' at -1, which is no count of "
                          f"ticks", faults)
        for rule in ("bench.biome_box", "bench.biome_box_twin"):
            self.assertIn(f"{rule}: pins the set of step 1, which is no Biome step", faults)
            self.assertIn(f"{rule}: pins step 3's set at True, which is no count of "
                          f"cells", faults)

    def test_a_twin_shares_its_rules_pins(self):
        self.assertIs(pm.bench_pins("bench.clock_wait_twin"),
                      pm.BENCH_PINS["bench.clock_wait"])
        self.assertEqual(pm.bench_pins("bench.lamp_line"), {})
        self.assertEqual(pm.bench_pins("bench.lamp_line_twin"), {})

    # -- bench.clock_wait

    def test_the_clock_wait_holds_not_met_at_once_and_met_6000_on(self):
        result = pm.evaluate(self.cases["bench.clock_wait"], _clock_copy())
        self.assertTrue(result.held, result.failures)
        self.assertEqual(result.measures, {"at_start": None, "dusk": 6000, "lit": 6000})

    def test_a_clock_that_meets_the_wait_at_once_fails_at_start(self):
        # X2's fault: a clock run on through the chunk wait meets every wait
        # at the step, so the case's own lamp being lit proves nothing.
        result = pm.evaluate(self.cases["bench.clock_wait"], _clock_copy(at_start=0, dusk=0))
        self.assertFalse(result.held)
        self.assertEqual(result.measures, {"at_start": 0, "dusk": 0, "lit": 0})
        self.assertEqual([(f.step, f.kind) for f in result.failures],
                         [("at_start", "pinned"), ("dusk", "pinned")])
        first = result.failures[0]
        self.assertEqual(first.asked, "the clock short of 18000 until its window closed")
        self.assertEqual(first.found, "the clock at 18000 or more 0 ticks after the step")
        expect, observed, tick = pm._failure_parts(first)
        self.assertEqual(expect, "at_start asked the clock short of 18000 until its "
                                 "window closed")

    def test_a_dusk_a_tick_off_fails(self):
        for dusk in (5999, 6001):
            with self.subTest(dusk=dusk):
                result = pm.evaluate(self.cases["bench.clock_wait"], _clock_copy(dusk=dusk))
                self.assertFalse(result.held)
                self.assertEqual(result.measures["dusk"], dusk)
                (failure,) = result.failures
                self.assertEqual((failure.step, failure.tick), ("dusk", dusk))
                self.assertEqual(failure.asked,
                                 "the clock at 18000 or more 6000 ticks after the step")

    def test_the_twins_standing_clock_fails_at_dusk_before_its_lamp(self):
        result = pm.evaluate(self.cases["bench.clock_wait_twin"],
                             _clock_copy(dusk=None, lit=False))
        self.assertFalse(result.held)
        self.assertEqual(result.measures, {"at_start": None, "dusk": None, "lit": 6200})
        self.assertEqual([(f.step, f.kind) for f in result.failures],
                         [("dusk", "pinned"), ("lit", "assertion")])
        self.assertEqual(result.failures[0].tick, 6200)
        self.assertEqual(result.failures[0].found,
                         "the clock short of 18000 until its window closed")

    def test_an_unpinned_clock_wait_is_a_measure_and_never_a_failure(self):
        with mock.patch.dict(pm.BENCH_PINS, {}, clear=True):
            result = pm.evaluate(self.cases["bench.clock_wait"],
                                 _clock_copy(at_start=0, dusk=0))
        self.assertTrue(result.held, result.failures)
        self.assertEqual(result.measures, {"at_start": 0, "dusk": 0, "lit": 0})

    def test_a_clock_event_off_its_steps_window_is_the_drivers_fault(self):
        case = self.cases["bench.clock_wait"]
        cases = {
            "counted from the stimulus": lambda e: e.update(window_from="stimulus"),
            "another span": lambda e: e.update(timeout=6000, expires=6000),
            "satisfied past its window": lambda e: e.update(satisfied=6201),
            "a clock short of a satisfied wait": lambda e: e.update(clock=17999),
            "no window recorded": lambda e: e.pop("expires"),
        }
        for what, change in cases.items():
            with self.subTest(what):
                copy = _clock_copy()
                change(copy["events"][2])
                with self.assertRaises(ValueError):
                    pm.evaluate(case, copy)

    # -- bench.biome_box

    def test_a_second_fill_of_the_same_biome_setting_nothing_holds(self):
        for first in (1, 1024, 4096):
            with self.subTest(first=first):
                result = pm.evaluate(self.cases["bench.biome_box"], _box_copy(first=first))
                self.assertTrue(result.held, result.failures)

    def test_a_second_fill_that_sets_cells_fails_by_its_pin(self):
        result = pm.evaluate(self.cases["bench.biome_box"], _box_copy(second=64))
        self.assertFalse(result.held)
        (failure,) = result.failures
        self.assertEqual((failure.step, failure.kind, failure.tick),
                         ("biome #3", "pinned", 0))
        self.assertEqual(failure.asked, f"its fill of {PLAINS} setting 0 cells")
        self.assertEqual(failure.found, "64 cells set")

    def test_the_twins_second_fill_of_another_biome_fails_by_it(self):
        result = pm.evaluate(self.cases["bench.biome_box_twin"],
                             _box_copy(second=512, second_biome="minecraft:desert"))
        self.assertFalse(result.held)
        self.assertEqual(result.failures[0].step, "biome #3")
        self.assertEqual(result.failures[0].asked,
                         "its fill of minecraft:desert setting 0 cells")

    def test_a_set_that_is_no_count_is_the_drivers_fault(self):
        for value in (None, -1, True, "0"):
            with self.subTest(value=value):
                copy = _box_copy()
                copy["events"][3]["set"] = value
                with self.assertRaises(ValueError):
                    pm.evaluate(self.cases["bench.biome_box"], copy)
        copy = _box_copy()
        del copy["events"][0]["set"]
        with self.assertRaises(ValueError):
            pm.evaluate(self.cases["bench.biome_box"], copy)

    def test_the_twins_reads_after_its_second_fill_fail_by_their_expect(self):
        result = pm.evaluate(self.cases["bench.biome_box_twin"],
                             _box_copy(second=512, second_biome="minecraft:desert"))
        self.assertEqual([(f.step, f.kind) for f in result.failures],
                         [("biome #3", "pinned"), ("low_again", "assertion"),
                          ("high_again", "assertion")])
        read = result.failures[1]
        self.assertEqual((read.cell, read.asked, read.found, read.tick),
                         ((-30, -4, -30), f"biome {PLAINS}", "biome minecraft:desert", 0))


#: The fortress's monster list as X9 recorded the mobs read at the bridge
#: (spike results, X3+X9+X11+X12), in ``getMobsAt``'s order: the
#: structure's ``spawn_overrides`` as 26.4's ``fortress.json`` lists them.
FORTRESS_MOBS = [["minecraft:blaze", 10], ["minecraft:zombified_piglin", 5],
                 ["minecraft:wither_skeleton", 8], ["minecraft:skeleton", 2],
                 ["minecraft:magma_cube", 3]]


class ReadExpectTests(unittest.TestCase):
    """A :class:`Read`'s ``expect``, judged against its ``record`` event:
    each dotted path read out of the event (a key of a mapping, or a plain
    index of a list), a path naming nothing -- or the driver's null --
    holding no value and no range, and every path that missed named in one
    failure at the read's tick and cell."""

    DATA_VERSION = 5141

    def _judge(self, step, payload, tick=7):
        failures = []
        pm._judge_read(step, step, {"label": step.name, "name": step.name, **payload},
                       tick, step.name, "reads", failures)
        return failures

    def test_a_path_reads_keys_and_list_indices(self):
        event = {"mobs": FORTRESS_MOBS, "fortress_bounds": True, "raid": None,
                 "fluid": {"id": "minecraft:water", "amount": 8, "source": True}}
        found = {
            "fluid.source": True, "fluid.amount": 8, "fortress_bounds": True,
            "mobs.2.0": "minecraft:wither_skeleton", "mobs.2.1": 8,
            "mobs.0": ["minecraft:blaze", 10],
            # The driver's null is read as None, a value no step holds.
            "raid": None,
        }
        for path, value in found.items():
            with self.subTest(path):
                self.assertEqual(pm.read_path(event, path), value)
        for path in ("fluid.level", "mobs.5.0", "mobs.02.0", "mobs.-1.0", "mobs.+1.0",
                     "mobs.first", "raid.active", "fortress_bounds.x", "fluid..source",
                     "fluid.source.", "mobs.2.0.x"):
            with self.subTest(path):
                self.assertIs(pm.read_path(event, path), pm._ABSENT)

    def test_a_value_holds_only_the_same_value_of_the_same_kind(self):
        holds = [(True, True), (False, False), (8, 8), (8.0, 8), (8, 8.0), ("a", "a")]
        misses = [(1, True), (True, 1), (0, False), ("true", True), ("8", 8), (8, "8"),
                  (None, False), (pm._ABSENT, False), (7, 8), ("b", "a")]
        for value, want in holds:
            with self.subTest(value=value, want=want):
                self.assertTrue(pm.read_holds(value, want))
        for value, want in misses:
            with self.subTest(value=value, want=want):
                self.assertFalse(pm.read_holds(value, want))

    def test_a_range_holds_a_number_in_it_and_presence_any_value_but_null(self):
        self.assertTrue(pm.read_holds(3, {"at_least": 3}))
        self.assertTrue(pm.read_holds(3.5, {"at_least": 3, "at_most": 4}))
        self.assertFalse(pm.read_holds(5, {"at_least": 3, "at_most": 4}))
        self.assertFalse(pm.read_holds(2, {"at_least": 3}))
        for value in (True, "3", None, pm._ABSENT, [3]):
            with self.subTest(value=value):
                self.assertFalse(pm.read_holds(value, {"at_most": 4}))
        for value in (0, False, "", [], {}):
            with self.subTest(value=value):
                self.assertTrue(pm.read_holds(value, {"present": True}))
                self.assertFalse(pm.read_holds(value, {"present": False}))
        for value in (None, pm._ABSENT):
            with self.subTest(value=value):
                self.assertFalse(pm.read_holds(value, {"present": True}))
                self.assertTrue(pm.read_holds(value, {"present": False}))

    def test_the_raids_read_holds_an_active_raid_and_fails_without_one(self):
        # bench.raid's rule read, as tools/bench_cases.py writes it.
        step = Read("raid", (4, 1, 3), raid=True, expect={"raid.active": True})
        self.assertEqual(self._judge(step, {"raid": {"active": True, "over": False},
                                            "is_village": True}), [])
        cases = {"an inactive raid": ({"raid": {"active": False}}, "raid.active false"),
                 "no raid": ({"raid": None}, "raid.active nothing"),
                 "no raid recorded at all": ({}, "raid.active nothing")}
        for what, (payload, found) in cases.items():
            with self.subTest(what):
                (failure,) = self._judge(step, payload)
                self.assertEqual((failure.step, failure.cell, failure.asked, failure.found,
                                  failure.tick, failure.kind),
                                 ("raid", (4, 1, 3), "raid.active true", found, 7,
                                  "assertion"))

    def test_the_fortress_read_holds_its_bounds_and_its_wither_skeleton(self):
        step = Read("mobs", (4, 1, 4), mobs="monster",
                    expect={"fortress_bounds": True, "mobs.2.0": "minecraft:wither_skeleton"})
        bridge = {"mobs": FORTRESS_MOBS, "category": "monster", "fortress_bounds": True}
        self.assertEqual(self._judge(step, bridge), [])
        # 16 off the start (X9): out of bounds, and the void's list empty.
        (failure,) = self._judge(step, {"mobs": [], "category": "monster",
                                        "fortress_bounds": False})
        self.assertEqual(failure.asked,
                         "fortress_bounds true, mobs.2.0 minecraft:wither_skeleton")
        self.assertEqual(failure.found, "fortress_bounds false, mobs.2.0 nothing")
        # Only what missed is named as found.
        moved = [list(mob) for mob in FORTRESS_MOBS]
        moved[1], moved[2] = moved[2], moved[1]
        (failure,) = self._judge(step, dict(bridge, mobs=moved))
        self.assertEqual(failure.found, "mobs.2.0 minecraft:zombified_piglin")

    def test_a_read_with_no_expect_is_recorded_and_never_judged(self):
        step = Read("raid", (4, 1, 3), raid=True)
        self.assertEqual(self._judge(step, {}), [])
        self.assertEqual(self._judge(step, {"raid": None}), [])

    def test_a_players_read_names_no_cell_and_renders_without_one(self):
        step = Read("given", player=True,
                    expect={"player.effects.minecraft:speed.amplifier": 1})
        held = {"player": {"effects": {"minecraft:speed": {"amplifier": 1,
                                                            "duration": 1000}}}}
        self.assertEqual(self._judge(step, held), [])
        (failure,) = self._judge(step, {"player": {"effects": {}}})
        self.assertIsNone(failure.cell)
        self.assertEqual(pm._failure_parts(failure),
                         ("given asked player.effects.minecraft:speed.amplifier 1",
                          "player.effects.minecraft:speed.amplifier nothing", 7))
        record = pm.failure_record(failure, 1, 0, "copy 0")
        self.assertEqual(record["expect"],
                         "given asked player.effects.minecraft:speed.amplifier 1")

    def test_a_range_and_a_presence_are_said_in_words(self):
        step = Read("pool", (1, 1, 1), fluid=True,
                    expect={"fluid.amount": {"at_least": 2, "at_most": 7},
                            "fluid.id": {"present": False}})
        (failure,) = self._judge(step, {"fluid": {"id": "minecraft:water", "amount": 8}})
        self.assertEqual(failure.asked,
                         "fluid.amount at least 2 and at most 7, fluid.id absent")
        self.assertEqual(failure.found, "fluid.amount 8, fluid.id minecraft:water")

    def test_the_biome_cases_read_held_and_its_twins_failed_in_evaluate(self):
        cases = {case.rule: case for case in pm.self_tests(
            self.DATA_VERSION, rules={"bench.biome", "bench.biome_twin"})}

        def copy(biome, filled):
            events = ([_biome_event(0, PLAINS, filled)] if filled is not None else [])
            return {"events": events + [_read_event(0, "biome", biome)],
                    "snapshots": {}, "samples": {}}

        result = pm.evaluate(cases["bench.biome"], copy(PLAINS, 64))
        self.assertTrue(result.held, result.failures)
        result = pm.evaluate(cases["bench.biome_twin"], copy("minecraft:desert", None))
        self.assertFalse(result.held)
        (failure,) = result.failures
        self.assertEqual((failure.step, failure.cell, failure.found),
                         ("biome", (1, 1, 1), "biome minecraft:desert"))


# -- the new steps judged, gate 9 and the record (S6) ------------------------

#: The bench's cases at 26.4, by rule, built once.
_BENCH: dict = {}


def _bench(rule: str):
    if not _BENCH:
        _BENCH.update((case.rule, case) for case in pm.self_tests(5141))
    return _BENCH[rule]


def _copy(*events, snapshots=None, samples=None, label="a", **fields) -> dict:
    """One copy as the driver writes it: ``events`` ``(tick, op,
    payload)``, and whatever ``fields`` add."""
    copy = {"label": label, "at": [0, 64, 0], "reference": [0, 64, 0], "hash": 0,
            "set_order": [], "occupied_before": 0,
            "events": [{"tick": tick, "op": op, **payload} for tick, op, payload in events],
            "snapshots": dict(snapshots or {}), "samples": dict(samples or {})}
    copy.update(fields)
    return copy


def _spawned(tick, name, *keys, failed=()):
    payload = {"name": name, "free_will": False, "finalize": False, "keys": list(keys)}
    if failed:
        payload["failed"] = list(failed)
    return (tick, "spawn", payload)


def _waited(label, tick, since, within, satisfied, by_type, *, step=True, **extra):
    """An entities ``wait_until`` as the driver writes it."""
    payload = {"label": label, "asks": "entities", "since": since,
               "satisfied": satisfied, "count": sum(by_type.values()),
               "by_type": dict(by_type), "keys": [], "considered": sum(by_type.values())}
    if step:
        payload.update(window_from="step", timeout=within, expires=tick + within)
    payload.update(extra)
    return (tick, "wait_until", payload)


def _counted(label, tick, by_type, **extra):
    payload = {"label": label, "name": label, "count": sum(by_type.values()),
               "by_type": dict(by_type), "keys": [], "considered": sum(by_type.values())}
    payload.update(extra)
    return (tick, "count", payload)


def _snap(case, tick, entities=None) -> dict:
    """A snapshot of ``case``'s box, all air, its entities as given."""
    width, height, depth = pm._structure_size(case)
    found = {"tick": tick, "palette": ["minecraft:air"],
             "cells": [0] * (width * height * depth), "block_entities": {}}
    if entities is not None:
        found["entities"] = list(entities)
    return found


CHEST = "minecraft:chest[facing=north,type=single,waterlogged=false]"
LEVER = "minecraft:lever[face=floor,facing=north,powered=true]"
CART = "placed:1,1,1:minecraft:minecart"
PIG = "minecraft:pig"
TNT = "minecraft:tnt"
WAKE = (0, "wake", {"immediate": [], "settle": [], "pending": 0})
PRESS = (0, "press", {"at": [0, 2, 1], "done": True,
                      "found": "minecraft:stone_button[face=wall,facing=east,powered=false]"})
STAND = (0, "player", {"at": [1, 1, 1]})


def _discarded(after, **fields) -> dict:
    """A copy of ``bench.discard``: the charge primed, discarded at tick
    11, and ``after`` counted in its box then."""
    case = _bench("bench.discard")
    use = (0, "use", {"at": [2, 1, 1], "done": True, "found": LEVER})
    found = {"count": 1, "by_type": {TNT: 1}, "keys": []}
    return _copy(use, _waited("primed", 0, 0, 5, 1, {TNT: 1}),
                 (11, "discard", found), _counted("_present_5", 11, after),
                 snapshots={"primed": _snap(case, 1), "_unchanged_7": _snap(case, 201)},
                 **fields)


class NewStepTests(unittest.TestCase):
    """Each step and keyword format 5 adds, judged by ``evaluate`` on a
    canned copy of a bench case built here: held, and failed. A
    measure counts from its window's origin, the last stimulus, or the
    step itself for a ``Present``, an ``AwaitClock`` and ``since="step"``."""

    def held(self, rule, copy):
        outcome = pm.evaluate(_bench(rule), copy)
        self.assertTrue(outcome.held, outcome.failures)
        return outcome

    def failed(self, rule, copy):
        outcome = pm.evaluate(_bench(rule), copy)
        self.assertFalse(outcome.held)
        return outcome.failures

    def counted_copy(self, baby=1):
        return _copy(_spawned(0, "pigs", "spawned:pigs:1", "spawned:pigs:2"),
                     _spawned(0, "piglet", "spawned:piglet"),
                     _waited("by_id", 0, 0, 20, 1, {PIG: 3}),
                     _counted("_present_3", 1, {PIG: 3}),
                     _counted("_present_4", 1, {PIG: baby} if baby else {}))

    def test_a_present_holds_its_count_and_measures_from_the_step(self):
        outcome = self.held("bench.entity_count", self.counted_copy())
        self.assertEqual(outcome.measures, {"by_id": 1})

    def test_a_windowed_presents_measure_counts_from_the_step_not_the_stimulus(self):
        """The spawns, the last stimulus, are at tick 0, and the step's
        first reading at tick 2: satisfied at 5, it measures 3, never 5."""
        copy = self.counted_copy()
        copy["events"][2] = {"tick": 2, "op": "wait_until",
                             **_waited("by_id", 2, 0, 20, 5, {PIG: 3})[2]}
        for event in copy["events"][3:]:
            event["tick"] = 5
        self.assertEqual(self.held("bench.entity_count", copy).measures, {"by_id": 3})

    def test_a_present_at_once_fails_on_another_count(self):
        (failure,) = self.failed("bench.entity_count", self.counted_copy(baby=0))
        self.assertEqual((failure.step, failure.cell, failure.found, failure.kind),
                         ("present #4", (1, 1, 1), "0 found", "assertion"))
        self.assertIn("1 minecraft:pig where", failure.asked)

    def test_a_windowed_present_that_ran_out_fails_and_measures_nothing(self):
        copy = self.counted_copy()
        copy["events"][2] = {"tick": 0, "op": "wait_until",
                             **_waited("by_id", 0, 0, 20, None, {PIG: 2})[2]}
        failures = self.failed("bench.entity_count", copy)
        self.assertEqual(failures[0].step, "by_id")
        self.assertEqual(failures[0].tick, 20)
        self.assertIn("within 20 ticks of the step at tick 0", failures[0].asked)
        self.assertIsNone(pm.evaluate(_bench("bench.entity_count"), copy).measures["by_id"])

    def test_a_present_whose_window_is_not_the_steps_is_the_drivers_fault(self):
        copy = self.counted_copy()
        copy["events"][2]["window_from"] = "stimulus"
        with self.assertRaisesRegex(ValueError, "counted its window as"):
            pm.evaluate(_bench("bench.entity_count"), copy)

    def test_a_key_the_copy_never_bound_is_the_drivers_fault(self):
        copy = self.counted_copy()
        copy["events"][4]["unbound"] = "spawned:nobody"
        with self.assertRaisesRegex(ValueError, "never bound"):
            pm.evaluate(_bench("bench.entity_count"), copy)

    def test_a_failed_spawn_is_a_failed_stimulus(self):
        held = _copy(_spawned(0, "zombie", "spawned:zombie"),
                     _waited("read_back", 0, 0, 20, 1, {"minecraft:zombie": 1}))
        self.held("bench.spawn", held)
        failed = _copy(_spawned(0, "zombie", failed=["spawned:zombie"]),
                       _waited("read_back", 0, 0, 20, None, {}))
        failures = self.failed("bench.spawn", failed)
        self.assertEqual((failures[0].step, failures[0].kind, failures[0].found),
                         ("the spawn", "stimulus", "spawned:zombie not spawned"))
        self.assertEqual(pm._failure_parts(failures[0])[0],
                         "the spawn at (2, 1, 2) found spawned:zombie not spawned")

    def holds_copy(self, found="minecraft:chest_minecart", items=None):
        record = {"label": "_holds_1", "entity": "placed:1,1,1:minecraft:chest_minecart",
                  "found": found}
        if found is not None:
            record["items"] = dict(items or {})
        return _copy((0, "wait_until", {"label": "in_chest", "at": [1, 0, 2], "since": 0,
                                        "window_from": "step", "timeout": 200,
                                        "expires": 200, "satisfied": 12, "state": CHEST,
                                        "items": {"minecraft:iron_ingot": 5}}),
                     (12, "record", record))

    def test_an_entitys_holds_reads_its_items_and_a_cells_counts_from_the_step(self):
        outcome = self.held("bench.entity_holds", self.holds_copy())
        self.assertEqual(outcome.measures, {"in_chest": 12})

    def test_an_entitys_holds_fails_where_its_entity_is_gone_or_holds_more(self):
        (failure,) = self.failed("bench.entity_holds", self.holds_copy(found=None))
        self.assertEqual((failure.cell, failure.found),
                         (None, "no entity placed:1,1,1:minecraft:chest_minecart"))
        self.assertEqual(
            pm._failure_parts(failure)[0],
            "holds #1 asked placed:1,1,1:minecraft:chest_minecart holds 0 "
            "minecraft:iron_ingot")
        (failure,) = self.failed("bench.entity_holds", self.holds_copy(
            items={"minecraft:iron_ingot": 1}))
        self.assertEqual(failure.found, "holds 1 minecraft:iron_ingot")

    def ranged(self, satisfied, count):
        use = (1, "use", {"at": [0, 3, 0], "done": True, "found": LEVER})
        wait = (1, "wait_until", {"label": "in_chest", "at": [2, 1, 2], "since": 1,
                                  "satisfied": satisfied, "state": CHEST,
                                  "items": {"minecraft:nether_wart": count}})
        return _copy(WAKE, use, wait)

    def test_a_holds_range_holds_inside_it_and_fails_outside_it(self):
        self.assertEqual(self.held("bench.count_range", self.ranged(30, 3)).measures,
                         {"in_chest": 29})
        (failure,) = self.failed("bench.count_range", self.ranged(None, 5))
        self.assertEqual((failure.asked, failure.found),
                         ("holds 2 to 4 minecraft:nether_wart",
                          "holds 5 minecraft:nether_wart"))
        with self.assertRaisesRegex(ValueError, "does not hold"):
            pm.evaluate(_bench("bench.count_range"), self.ranged(30, 5))

    def test_a_holds_range_fails_one_under_its_floor(self):
        """``at_least=2`` met by one fewer, 1, fails; 2, its floor, holds."""
        self.assertEqual(self.held("bench.count_range", self.ranged(30, 2)).measures,
                         {"in_chest": 29})
        (failure,) = self.failed("bench.count_range", self.ranged(None, 1))
        self.assertEqual((failure.asked, failure.found),
                         ("holds 2 to 4 minecraft:nether_wart",
                          "holds 1 minecraft:nether_wart"))
        with self.assertRaisesRegex(ValueError, "does not hold"):
            pm.evaluate(_bench("bench.count_range"), self.ranged(30, 1))

    def effect_window_case(self):
        """``bench.count_range`` with a player stood and an ``Effect``
        between its lever and its windowed ``Holds``: the one shape no
        bench case has, a window right after an effect."""
        case = _bench("bench.count_range")
        wake, use, holds = case.scenario.steps
        steps = Scenario(case.scenario.name, [Stand((1, 1, 1)), wake, use,
                                              Effect("minecraft:speed", 100), holds])
        return Case(case.rule, case.family, case.facing, case.mirrored, case.pin,
                    case.layout, case.placed, steps, steps, case.expect)

    def effect_window_copy(self, since):
        use = (1, "use", {"at": [0, 3, 0], "done": True, "found": LEVER})
        effect = (10, "effect", {"id": "minecraft:speed", "has": True})
        wait = (10, "wait_until", {"label": "in_chest", "at": [2, 1, 2], "since": since,
                                   "satisfied": 30, "state": CHEST,
                                   "items": {"minecraft:nether_wart": 3}})
        return _copy(STAND, WAKE, use, effect, wait)

    def test_an_effect_is_a_stimulus_so_a_window_after_it_counts_from_the_effect(self):
        """The driver's ``effect`` sets the copy's last stimulus, so the
        window after it counts from the effect at tick 10: satisfied at 30,
        it measures 20. An event counted from the lever at tick 1 is not
        this driver's."""
        case = self.effect_window_case()
        outcome = pm.evaluate(case, self.effect_window_copy(10))
        self.assertTrue(outcome.held, outcome.failures)
        self.assertEqual(outcome.measures, {"in_chest": 20})
        with self.assertRaisesRegex(ValueError, "the last stimulus was at tick 10"):
            pm.evaluate(case, self.effect_window_copy(1))

    def windowed(self, *, step):
        put = (0, "put", {"at": [0, 1, 1], "found": "minecraft:hopper[enabled=true,"
                          "facing=east]", "before": None, "done": True})
        payload = {"label": "all_in", "at": [5, 1, 1], "since": 0, "satisfied": 500,
                   "state": CHEST, "items": {"minecraft:iron_ingot": 64}}
        if step:
            payload.update(window_from="step", timeout=60, expires=560)
        return _copy(WAKE, put, (500, "wait_until", payload))

    def test_since_step_counts_its_window_and_its_measure_from_the_step(self):
        self.assertEqual(self.held("bench.window", self.windowed(step=True)).measures,
                         {"all_in": 0})
        (failure,) = self.failed("bench.window_twin", self.windowed(step=False))
        self.assertIn("within 60 ticks of the stimulus at tick 0", failure.asked)
        with self.assertRaisesRegex(ValueError, "counted its window as"):
            pm.evaluate(_bench("bench.window"), self.windowed(step=False))
        with self.assertRaisesRegex(ValueError, "counted its window from 'step'"):
            pm.evaluate(_bench("bench.window_twin"), self.windowed(step=True))

    def sampled(self, cells, gone=None, key=CART):
        rows = [[tick, *cell, "1.5", "1.0", "1.5", "0.0"] for tick, cell in cells]
        sample = {"entity": key, "every": 5, "rows": rows}
        if gone is not None:
            sample["gone"] = gone
        return _copy(PRESS, samples={"ride": sample})

    def test_a_follow_holds_where_it_moves_and_every_row_found_it(self):
        self.held("bench.entity_sample", self.sampled([(0, (1, 1, 1)), (5, (3, 1, 1))]))
        (failure,) = self.failed("bench.entity_sample",
                                 self.sampled([(0, (1, 1, 1)), (5, (1, 1, 1))]))
        self.assertEqual((failure.step, failure.asked, failure.found),
                         ("ride", f"{CART} moving", "1 cells"))
        failures = self.failed("bench.entity_sample",
                               self.sampled([(0, (1, 1, 1)), (5, (3, 1, 1))], gone=10))
        self.assertEqual((failures[0].found, failures[0].tick), (f"{CART} gone", 10))
        with self.assertRaisesRegex(ValueError, "followed"):
            pm.evaluate(_bench("bench.entity_sample"), self.sampled([], key="spawned:x"))

    def brained(self, panic):
        rows = [[tick, 2, 1, 1, "2.5", "1.0", "1.5", "0.0", 1, int(panic and tick == 5)]
                for tick in (0, 5, 10)]
        return _copy(_spawned(0, "zombie", "spawned:zombie"),
                     _spawned(0, "villager", "spawned:villager"),
                     samples={"watch": {"entity": "spawned:villager", "every": 5,
                                        "brain": ["minecraft:nearest_hostile"],
                                        "flags": ["panic"], "rows": rows}})

    def test_a_follows_expect_reads_its_bits(self):
        self.held("bench.brain_read", self.brained(True))
        (failure,) = self.failed("bench.brain_read", self.brained(False))
        self.assertEqual((failure.asked, failure.found),
                         ("panic on in some row", "panic never on"))

    def test_an_unchanged_with_entities_compares_them(self):
        case = _bench("bench.entities_snapshot")
        cart = {"key": CART, "type": "minecraft:minecart", "cell": [1, 1, 1],
                "resting": True, "vehicle": None}
        moved = dict(cart, cell=[2, 1, 1])
        held = _copy(snapshots={"rest": _snap(case, 0, [cart]),
                                "_unchanged_2": _snap(case, 100, [cart])})
        self.held("bench.entities_snapshot", held)
        failed = _copy(snapshots={"rest": _snap(case, 0, [cart]),
                                  "_unchanged_2": _snap(case, 100, [moved])})
        (failure,) = self.failed("bench.entities_snapshot_twin", failed)
        self.assertEqual((failure.step, failure.kind), ("held", "unchanged"))
        self.assertIn('"cell":[2,1,1]', failure.found)
        bare = _copy(snapshots={"rest": _snap(case, 0, [cart]),
                                "_unchanged_2": _snap(case, 100)})
        with self.assertRaisesRegex(ValueError, "recorded no entities"):
            pm.evaluate(case, bare)

    def discarded(self, after):
        return _discarded(after)

    def test_a_discard_is_a_stimulus_and_the_count_after_it_is_judged(self):
        self.held("bench.discard", self.discarded({}))
        (failure,) = self.failed("bench.discard", self.discarded({TNT: 1}))
        self.assertEqual((failure.step, failure.found),
                         ("present #5", "1 found: 1 minecraft:tnt"))

    def hurt(self, hits):
        return _copy(STAND, _spawned(0, "zombie", "spawned:zombie"),
                     (0, "hurt", {"hits": hits}),
                     _waited("orbs", 0, 0, 60, 3, {"minecraft:experience_orb": 2}))

    def test_a_hurt_that_hit_nothing_is_a_failed_stimulus(self):
        self.held("bench.player_hurt", self.hurt([{"key": "spawned:zombie",
                                                   "type": "minecraft:zombie",
                                                   "hurt": True, "health": 0.0}]))
        (failure,) = self.failed("bench.player_hurt", self.hurt([]))
        self.assertEqual((failure.step, failure.kind, failure.found),
                         ("the hurt", "stimulus", "none in the box"))

    def ridden(self, ridden):
        rests = [_waited("ridden_rests", 0, 0, 600, 100, {"minecraft:minecart": 1}),
                 _waited("empty_rests", 100, 0, 600, 140, {"minecraft:minecart": 1})]
        return _copy(STAND, (0, "ride", {"key": CART, "ridden": ridden,
                                         "passenger": ridden}),
                     PRESS, (0, "press", dict(PRESS[2], at=[0, 2, 3])), *rests)

    def test_a_ride_not_taken_is_a_failed_stimulus_naming_no_cell(self):
        self.held("bench.player_ride", self.ridden(True))
        (failure,) = self.failed("bench.player_ride", self.ridden(False))
        self.assertEqual((failure.step, failure.cell, failure.found),
                         ("the ride", None, f"{CART} not ridden"))
        self.assertEqual(pm._failure_parts(failure),
                         (f"the ride found {CART} not ridden", None, None))

    def effected(self, has):
        effects = {"effects": {"minecraft:speed": {"amplifier": 1, "duration": 1000}}}
        return _copy(STAND, (0, "effect", {"id": "minecraft:speed", "has": has}),
                     (0, "record", {"label": "given", "name": "given", "player": effects}),
                     (100, "record", {"label": "later", "name": "later",
                                      "player": effects}))

    def test_an_effect_the_player_lacks_fails(self):
        self.held("bench.player_effect", self.effected(True))
        (failure,) = self.failed("bench.player_effect", self.effected(False))
        self.assertEqual((failure.step, failure.found),
                         ("the effect", "the player without minecraft:speed"))

    def raided(self, raiders_since):
        villagers = [_spawned(0, f"v{i}", f"spawned:v{i}") for i in range(3)]
        return _copy(STAND, *villagers,
                     _waited("homes", 0, 0, 1200, 40, {"minecraft:villager": 3}),
                     (40, "effect", {"id": "minecraft:raid_omen", "has": True}),
                     (41, "raid", {"raid": {"active": True}, "is_village": True}),
                     (41, "record", {"label": "raid", "name": "raid", "at": [4, 1, 3],
                                     "raid": {"active": True}}),
                     _waited("raiders", 41, raiders_since, 800, 141,
                             {"minecraft:pillager": 2}))

    def test_a_raid_is_a_stimulus_and_an_effect_is_not(self):
        outcome = self.held("bench.raid", self.raided(41))
        self.assertEqual(outcome.measures, {"homes": 40, "raiders": 100})
        with self.assertRaisesRegex(ValueError, "the last stimulus was at tick 41"):
            pm.evaluate(_bench("bench.raid"), self.raided(0))
        with self.assertRaisesRegex(ValueError, "the last stimulus was at tick 41"):
            pm.evaluate(_bench("bench.raid"), self.raided(40))

    def placed(self, tick, since, satisfied):
        lamp = "minecraft:redstone_lamp[lit=true]" if satisfied is not None else LAMP_OFF
        return _copy((tick, "place", {"at": [2, 1, 1], "was": "minecraft:air", "set": True,
                                      "state": "minecraft:redstone_block"}),
                     (tick, "wait_until", {"label": "lit", "at": [1, 1, 1], "since": since,
                                           "satisfied": satisfied, "state": lamp}))

    def test_a_place_is_a_stimulus_its_window_counts_from(self):
        self.assertEqual(self.held("bench.place", self.placed(3, 3, 5)).measures,
                         {"lit": 2})
        self.failed("bench.place_twin", self.placed(3, 3, None))
        with self.assertRaisesRegex(ValueError, "counted from tick 0"):
            pm.evaluate(_bench("bench.place"), self.placed(3, 0, 5))

    def used(self, carts):
        use = {"clicked": [1, 0, 2], "before": [], "after": [], "answer": "SUCCESS",
               "new": []}
        return _copy(STAND, (0, "use_item", use), (0, "use_item", dict(use, new=[CART])),
                     (0, "record", {"label": "sapling", "at": [1, 1, 2],
                                    "state": "minecraft:oak_sapling[stage=0]"}),
                     _counted("cart", 0, {"minecraft:minecart": carts} if carts else {}))

    def test_a_used_items_answer_is_recorded_and_what_it_made_is_counted(self):
        self.held("bench.player_use", self.used(1))
        (failure,) = self.failed("bench.player_use_twin", self.used(0))
        self.assertEqual(failure.step, "cart")

    def test_the_events_no_step_wrote_are_passed_over_by_the_steps(self):
        copy = self.counted_copy()
        copy["events"].insert(3, {"tick": 1, "op": "fuse_guard", "cell": [2, 1, 2],
                                  "fuse": 10})
        outcome = pm.evaluate(_bench("bench.entity_count"), copy)
        self.assertEqual([f.kind for f in outcome.failures], ["containment"])


def _guarded(*, guard=True, alive=0, swept=True, label="a", **fields) -> dict:
    """A copy of ``bench.fuse_guard`` or ``bench.discard``'s opening as the
    driver writes it: the charge primed and counted, and, with ``guard``,
    the fuse guard taking it inside the claim at tick 71."""
    case = _bench("bench.fuse_guard")
    use = (0, "use", {"at": [2, 1, 1], "done": True, "found": LEVER})
    events = [use, _waited("primed", 0, 0, 5, 1, {TNT: 1})]
    if guard:
        events.append((71, "fuse_guard", {"cell": [2, 1, 2], "fuse": 10}))
    if isinstance(swept, dict):
        fields["swept"] = swept
    elif swept:
        fields["swept"] = {"keyed": {}, "fresh": {}, "alive": alive}
    fields.setdefault("keys", {})
    return _copy(*events, label=label,
                 snapshots={"primed": _snap(case, 1), "_unchanged_4": _snap(case, 201)},
                 **fields)


class TripTests(unittest.TestCase):
    """:func:`probe_machines.copy_trips`: each finding of a copy that gate 9
    names, and a copy that met one failing by ``containment: <trip>``."""

    def trips(self, rule, copy):
        return pm.copy_trips(_bench(rule), copy, "copy a")

    def test_a_contained_copy_trips_nothing_and_keeps_its_trace(self):
        copy = _guarded(guard=False)
        self.assertEqual(self.trips("bench.fuse_guard", copy), ())
        trace, digest = pm.traced(_bench("bench.fuse_guard"), copy)
        self.assertNotIn("containment", trace)
        self.assertEqual(digest, pm.trace_digest(pm.normalize(copy)))

    def test_each_finding_is_a_trip(self):
        self.assertEqual(self.trips("bench.fuse_guard", _guarded()), ("fuse_guard",))
        escaped = _copy(keys={"spawned:x": "u"},
                        escaped=[{"key": "spawned:x", "cell": [40, 1, 1]}])
        self.assertEqual(self.trips("bench.escape_twin", escaped), ("escaped",))
        biome = _copy((0, "biome", {"biome": PLAINS, "set": 0,
                                    "errors": ["not loaded", "again"]}))
        self.assertEqual(self.trips("bench.biome", biome), ("biome: not loaded",))
        # A reserved form: the driver's raid writes no error today (see
        # copy_trips), so this event is one a later driver would write.
        raid = _copy((0, "raid", {"raid": None, "is_village": False, "error": "no player"}))
        self.assertEqual(self.trips("bench.raid", raid), ("raid: no player",))

    def test_a_raid_the_driver_writes_trips_nothing_even_with_no_raid_made(self):
        """The driver's own raid event -- ``raid`` an object or null, and
        ``is_village`` -- carries no error, so it trips nothing: a null
        raid is for the steps after it to judge."""
        for made in (None, {"active": True}):
            with self.subTest(raid=made):
                raid = _copy((0, "raid", {"raid": made, "is_village": made is not None}))
                self.assertEqual(self.trips("bench.raid", raid), ())

    def test_a_fresh_type_its_leaves_do_not_name_is_left(self):
        swept = {"keyed": {}, "fresh": {"minecraft:zombie": 2, "minecraft:chicken": 1,
                                        "minecraft:skeleton": 1}, "alive": 0}
        self.assertEqual(self.trips("bench.player_near", _copy(swept=swept)),
                         ("left: minecraft:skeleton",))
        swept = {"keyed": {}, "fresh": {"minecraft:pillager": 1, "minecraft:witch": 1,
                                        "minecraft:iron_golem": 1, "minecraft:item": 3,
                                        "minecraft:arrow": 2, "minecraft:cow": 1},
                 "alive": 0}
        self.assertEqual(self.trips("bench.raid", _copy(swept=swept)),
                         ("left: minecraft:cow",))
        swept = {"keyed": {}, "fresh": {"minecraft:zombie": 1, "minecraft:creeper": 1,
                                        "minecraft:chicken": 1, PIG: 1}, "alive": 0}
        self.assertEqual(self.trips("bench.env_night_spawn", _copy(swept=swept)),
                         (f"left: {PIG}",))

    def test_a_group_the_table_does_not_hold_is_the_harness_fault(self):
        self.assertTrue(pm.left_named("minecraft:vindicator", ("#minecraft:raiders",), "w"))
        self.assertFalse(pm.left_named(PIG, ("category:monster",), "w"))
        with self.assertRaisesRegex(ValueError, "cannot read"):
            pm.left_named(PIG, ("#minecraft:undead",), "w")
        # Every type a group names is an id the game has.
        from heaton_voxel.craft import item_registry
        for group, kinds in pm.LEAF_GROUPS.items():
            with self.subTest(group=group):
                self.assertLessEqual(kinds, set(item_registry.ENTITY_IDS))

    def test_a_copy_that_tripped_fails_by_containment(self):
        outcome = pm.evaluate(_bench("bench.fuse_guard"), _guarded())
        self.assertFalse(outcome.held)
        (failure,) = outcome.failures
        record = pm.failure_record(failure, 1, 1, "a")
        self.assertEqual((record["expect"], record["observed"], record["tick"]),
                         ("containment: fuse_guard", None, None))
        self.assertTrue(pm.evaluate(_bench("bench.fuse_guard"), _guarded(guard=False)).held)


class GateNineTests(unittest.TestCase):
    """Gate 9's three clauses (:func:`probe_machines.containment_faults`),
    its tally of a run (:func:`probe_machines.gate9_faults`) and the line
    it ends with."""

    def faults(self, rule, copy):
        trips = pm.copy_trips(_bench(rule), copy, "copy a")
        return pm.containment_faults(_bench(rule), copy, trips, "copy a")

    def test_a_case_built_to_trip_must_trip_and_nothing_else_may(self):
        self.assertEqual(self.faults("bench.fuse_guard", _guarded()), [])
        (fault,) = self.faults("bench.fuse_guard", _guarded(guard=False))
        self.assertIn("tripped nothing, and its plan names fuse_guard", fault)
        self.assertEqual(self.faults("bench.discard", _guarded(guard=False)), [])
        (fault,) = self.faults("bench.discard", _guarded())
        self.assertIn("tripped fuse_guard, and its plan names no trip", fault)

    def test_an_unplanned_copy_carrying_what_only_a_plan_makes_faults(self):
        plain = _copy(WAKE, (1, "use", {"at": [0, 3, 0], "done": True, "found": LEVER}))
        self.assertEqual(self.faults("bench.count_range", plain), [])
        carrying = {
            "keys": dict(keys={"spawned:x": "u"}),
            "swept": dict(swept={"keyed": {}, "fresh": {}, "alive": 0}),
            "escaped": dict(keys={"spawned:x": "u"},
                            escaped=[{"key": "spawned:x", "cell": [9, 9, 9]}]),
        }
        for mark, fields in carrying.items():
            with self.subTest(mark=mark):
                copy = dict(plain, **fields)
                faults = self.faults("bench.count_range", copy)
                self.assertTrue(any("rule 2" in fault and mark in fault for fault in faults),
                                faults)
        spawned = dict(plain, events=plain["events"] + [
            {"tick": 2, "op": "spawn", "name": "x", "keys": []}])
        (fault,) = self.faults("bench.count_range", spawned)
        self.assertIn("event spawn: rule 2", fault)

    def test_a_planned_copy_must_sweep_and_leave_nothing_keyed_alive(self):
        (fault,) = self.faults("bench.discard", _guarded(guard=False, alive=1))
        self.assertIn("1 keyed entities still alive", fault)
        (fault,) = self.faults("bench.discard", _guarded(guard=False, swept=False))
        self.assertIn("recorded no sweep", fault)

    def judged(self, rule, copies):
        judging = pm._Judge(_bench(rule))
        for repeat, copy in enumerate(copies, 1):
            judging.add(1, repeat, copy)
        return judging

    def test_a_run_counts_its_cases_contained_and_tripped_as_built(self):
        account: dict = {}
        tripped = self.judged("bench.fuse_guard", [_guarded(), _guarded(label="b")])
        self.assertEqual(pm.gate9_faults(tripped, account), [])
        alive = _discarded({}, keys={}, swept={"keyed": {}, "fresh": {}, "alive": 1})
        contained = self.judged("bench.discard", [alive])
        self.assertEqual(len(pm.gate9_faults(contained, account)), 1)
        unplanned = self.judged("bench.count_range", [_copy(
            WAKE, (1, "use", {"at": [0, 3, 0], "done": True, "found": LEVER}),
            (1, "wait_until", {"label": "in_chest", "at": [2, 1, 2], "since": 1,
                               "satisfied": 30, "state": CHEST,
                               "items": {"minecraft:nether_wart": 3}}))])
        self.assertEqual(pm.gate9_faults(unplanned, account), [])
        self.assertEqual(account, {"planned": 2, "contained": 1, "tripped": 1})
        self.assertEqual(pm.gate9_line(account), "gate 9: 1 cases contained, 1 tripped as built")

    def test_more_than_eight_faults_are_counted_past_the_eighth(self):
        judging = self.judged("bench.fuse_guard",
                              [_guarded(guard=False, label=str(i)) for i in range(10)])
        faults = pm.gate9_faults(judging, {})
        self.assertEqual(len(faults), 9)
        self.assertIn("10 faults in all", faults[-1])


class RecordTests(unittest.TestCase):
    """``case_record``'s ``plan`` and ``containment``, written only where
    there is something to say, and read back by the scenario's own check."""

    @staticmethod
    def check(record):
        def need(ok, why):
            if not ok:
                raise AssertionError(why)
        sc = importlib.import_module("heaton_voxel.craft.build.machines.scenario")
        sc._check_plan_fields(record, need)

    def test_a_tripped_case_records_its_plan_and_its_containment(self):
        judging = pm._Judge(_bench("bench.fuse_guard"))
        judging.add(1, 1, _guarded(swept=True))
        judging.add(1, 2, _guarded(label="b", swept={
            "keyed": {TNT: 1}, "fresh": {}, "alive": 0}))
        judgment = judging.judgment()
        self.assertEqual(judgment.verdict, "fail")
        record = pm.case_record(judgment)
        self.assertEqual(record["plan"], {"explosive": True, "trips": ["fuse_guard"],
                                          "entities": True})
        self.assertEqual(record["containment"], {
            "trips": ["fuse_guard"],
            "swept": {"keyed": {TNT: 1}, "fresh": {}, "alive": 0}})
        self.assertEqual(record["failures"][0]["expect"], "containment: fuse_guard")
        self.check(record)

    def test_a_case_naming_no_plan_records_neither(self):
        judging = pm._Judge(_bench("bench.count_range"))
        judging.add(1, 1, _copy(
            WAKE, (1, "use", {"at": [0, 3, 0], "done": True, "found": LEVER}),
            (1, "wait_until", {"label": "in_chest", "at": [2, 1, 2], "since": 1,
                               "satisfied": 30, "state": CHEST,
                               "items": {"minecraft:nether_wart": 3}})))
        record = pm.case_record(judging.judgment())
        self.assertNotIn("plan", record)
        self.assertNotIn("containment", record)


class StrayTests(unittest.TestCase):
    """What the end sweep found in a reaching copy's forced chunks outside
    its claim (``swept.strays``, :func:`probe_machines.strays_of`): an
    escape. P-spike's raid swept two pillagers inside its claim while the
    rest of its wave stood in the chunks the copy forced past it, and gate
    9 called it contained; with the driver's margin sweep the same copy
    records them as strays, and gate 9 trips it."""

    SPIKE = {"keyed": {"minecraft:villager": 3}, "fresh": {"minecraft:pillager": 2},
             "alive": 0}

    def test_the_spike_raids_sweep_trips_once_its_strays_are_read(self):
        raid = _bench("bench.raid")
        inside = _copy(swept=dict(self.SPIKE))
        self.assertEqual(pm.copy_trips(raid, inside, "copy a"), ())
        found = _copy(swept=dict(self.SPIKE, strays={"minecraft:pillager": 2}))
        trips = pm.copy_trips(raid, found, "copy a")
        self.assertEqual(trips, ("escaped",))
        (fault,) = pm.containment_faults(raid, found, trips, "copy a")
        self.assertIn("tripped escaped (its sweep found 2 minecraft:pillager in its "
                      "forced chunks outside its claim), and its plan names no trip",
                      fault)
        # None found is no trip.
        none = _copy(swept=dict(self.SPIKE, strays={}))
        self.assertEqual(pm.copy_trips(raid, none, "copy a"), ())

    def test_a_sweep_that_names_no_strays_looked_at_its_claim_alone(self):
        self.assertEqual(pm.strays_of(dict(self.SPIKE), "copy a"), {})
        self.assertEqual(pm.strays_of(None, "copy a"), {})
        self.assertEqual(pm.swept_of({"swept": dict(self.SPIKE)}, "copy a")["strays"], {})
        self.assertEqual(
            pm.swept_of({"swept": dict(self.SPIKE, strays={"b": 1, "a": 2})},
                        "copy a")["strays"], {"a": 2, "b": 1})

    def test_strays_not_in_the_drivers_form_are_the_harness_fault(self):
        for strays in ([], {"minecraft:pig": 0}, {"minecraft:pig": True},
                       {"minecraft:pig": 1.0}, {1: 1}):
            with self.subTest(strays=strays):
                with self.assertRaises(ValueError):
                    pm.strays_of(dict(self.SPIKE, strays=strays), "copy 7")

    def test_a_record_carries_strays_only_where_a_copy_found_some(self):
        judging = pm._Judge(_bench("bench.fuse_guard"))
        judging.add(1, 1, _guarded(swept={
            "keyed": {}, "fresh": {}, "alive": 0, "strays": {}}))
        self.assertEqual(judging.containment(), {
            "trips": ["fuse_guard"], "swept": {"keyed": {}, "fresh": {}, "alive": 0}})
        self.assertEqual(judging.gate9, [])
        judging.add(1, 2, _guarded(label="b", swept={
            "keyed": {}, "fresh": {}, "alive": 0, "strays": {PIG: 1}}))
        held = judging.containment()
        self.assertEqual(held["trips"], ["escaped", "fuse_guard"])
        self.assertEqual(held["swept"]["strays"], {PIG: 1})
        self.assertTrue(judging.gate9)
        account: dict = {}
        pm.gate9_faults(judging, account)
        self.assertEqual(account["contained"], 0)


class MadeTests(unittest.TestCase):
    """What a copy's own discards made (``swept.made``,
    :func:`probe_machines.made_of`). P-spike's second attempt swept a
    chest cart resting in its claim; ``Entity.discard`` destroys, so its
    1,727 ingots dropped as about 100 item entities into the claim just
    swept, the forced margin's pass counted them as strays, and gate 9
    called a cart that never moved an escape. The driver now empties every
    container before it discards it and counts whatever else a discard
    makes under ``made``, which gate 9 refuses as the driver's, never as a
    trip of the machine's."""

    CART = "minecraft:chest_minecart"
    ITEM = "minecraft:item"
    # pilot.cart_station_chest's sweep in P-spike's second attempt (copy
    # c011 of 1.1), and what the driver writes of it now.
    SPILLED = {"keyed": {CART: 1}, "fresh": {}, "alive": 0, "strays": {ITEM: 100}}
    EMPTIED = {"keyed": {CART: 1}, "fresh": {}, "alive": 0, "strays": {}}

    def test_the_spike_carts_sweep_read_its_own_spill_as_an_escape(self):
        # The record the old driver wrote: no reader can tell the spill
        # from an escape, which is why the driver must make none.
        case = _bench("bench.entity_holds")
        self.assertEqual(pm.copy_trips(case, _copy(swept=dict(self.SPILLED)), "copy c011"),
                         ("escaped",))
        self.assertEqual(pm.copy_trips(case, _copy(swept=dict(self.EMPTIED)), "copy c011"), ())

    def test_a_sweep_whose_discards_made_something_is_gate_nines_fault_and_no_trip(self):
        case = _bench("bench.entity_holds")
        made = _copy(swept=dict(self.EMPTIED, made={self.ITEM: 100}))
        trips = pm.copy_trips(case, made, "copy c011")
        self.assertEqual(trips, ())
        (fault,) = pm.containment_faults(case, made, trips, "copy c011")
        self.assertIn("gate 9: copy c011's discards made 100 minecraft:item, which the "
                      "driver took, and the sweep makes nothing", fault)
        self.assertEqual(pm.containment_faults(case, _copy(swept=dict(self.EMPTIED)), (),
                                               "copy c011"), [])

    def test_made_is_read_in_the_drivers_form_and_the_harness_fault_otherwise(self):
        self.assertEqual(pm.made_of(dict(self.EMPTIED), "copy a"), {})
        self.assertEqual(pm.made_of(None, "copy a"), {})
        self.assertEqual(pm.swept_of({"swept": dict(self.EMPTIED)}, "copy a")["made"], {})
        self.assertEqual(
            pm.swept_of({"swept": dict(self.EMPTIED, made={"b": 1, "a": 2})},
                        "copy a")["made"], {"a": 2, "b": 1})
        for made in ([], {PIG: 0}, {PIG: True}, {PIG: 1.0}, {1: 1}):
            with self.subTest(made=made):
                with self.assertRaises(ValueError):
                    pm.made_of(dict(self.EMPTIED, made=made), "copy 7")

    def test_the_judge_sums_made_and_writes_it_only_where_a_copy_made_some(self):
        judging = pm._Judge(_bench("bench.fuse_guard"))
        judging.add(1, 1, _guarded(swept={"keyed": {}, "fresh": {}, "alive": 0}))
        self.assertNotIn("made", judging.containment()["swept"])
        self.assertEqual(judging.gate9, [])
        judging.add(1, 2, _guarded(label="b", swept={
            "keyed": {}, "fresh": {}, "alive": 0, "made": {PIG: 1}}))
        held = judging.containment()
        self.assertEqual(held["trips"], ["fuse_guard"])
        self.assertEqual(held["swept"]["made"], {PIG: 1})
        self.assertNotIn("strays", held["swept"])
        self.assertTrue(judging.gate9)
        account: dict = {}
        pm.gate9_faults(judging, account)
        self.assertEqual(account["contained"], 0)


class DryRunTests(unittest.TestCase):
    """The bench's 104 cases planned: no batch stands a copy's player
    beside a case that stands none."""

    def test_no_batch_mixes_a_player_case_with_a_playerless_one(self):
        cases = pm.self_tests(5141)
        self.assertEqual(len(cases), 104)
        for launch in (1, 2):
            _, plan = pm.plan_launch(cases, launch, repeats=pm.REPEATS, reach=pm.PLAYER_REACH,
                                     classes=None, seams=pm.SEAMS)
            for batch, ids in plan["batches"].items():
                with self.subTest(launch=launch, batch=batch):
                    standing = {bool(plan["cases"][i].case.scenario.players) for i in ids}
                    self.assertEqual(len(standing), 1, batch)


if __name__ == "__main__":
    unittest.main()
