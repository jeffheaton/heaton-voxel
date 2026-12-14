"""H1's half of ``tools/game_harness.py``: the named environments, a test
instance's dimension, and the driver's plan fields a protocol-2 input
carries. None of it starts the game: what the game was asked is held by
the canned run's own pack and input (``fixtures/machines/canned/``), and
what the jar's codecs read by tables read off the 26.4 jar with javap.
"""

import gzip
import json
import os
import re
import sys
import tempfile
import unittest

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(_ROOT, "tools"))

import game_harness as gh  # noqa: E402
from heaton_voxel.craft.build.machines import scenario  # noqa: E402
from heaton_voxel.schem import Schematic  # noqa: E402

CANNED = os.path.join(_ROOT, "fixtures", "machines", "canned")
#: The canned run's game wrote its pack at this data pack format (26.3's);
#: the pack's text is otherwise the game's to read and not the format's.
CANNED_PACK_FORMAT = 121
#: The nine keys of every committed case's input, in order.
NINE = ["protocol", "id", "mode", "structure", "size", "margin", "await_seconds",
        "runs", "steps"]
#: The seven keys of every committed case's test instance, in order.
SEVEN = ["type", "environment", "function", "structure", "max_ticks", "setup_ticks",
         "required"]

#: Every game rule an environment may set, as 26.4's ``GameRules`` registers
#: it (javap, 2026-12-13): a boolean with its default, or an integer with
#: its default and its least value (``registerInteger``'s last argument).
#: ``GameRuleMap.CODEC`` reads each by its id and its own kind.
JAR_RULES = {
    "minecraft:advance_time": ("bool", True),
    "minecraft:advance_weather": ("bool", True),
    "minecraft:random_tick_speed": ("int", 3, 0),
    "minecraft:spawn_mobs": ("bool", True),
    "minecraft:spawn_monsters": ("bool", True),
    "minecraft:spawn_patrols": ("bool", True),
    "minecraft:spawn_phantoms": ("bool", True),
    "minecraft:spawn_wandering_traders": ("bool", True),
    "minecraft:spawn_wardens": ("bool", True),
    "minecraft:water_source_conversion": ("bool", True),
}
#: ``TestEnvironmentDefinition``'s dispatch (26.4, javap, 2026-12-13): each
#: type the codec registers, and the fields of the three this harness
#: writes -- ``AllOf``'s ``definitions``, ``SetGameRules``' ``rules``,
#: ``ClockTime``'s ``clock`` (a ``WorldClock``) and ``time``
#: (``ExtraCodecs.NON_NEGATIVE_INT``), and ``Weather``'s ``weather``, one of
#: its ``Type``'s serialized names.
JAR_TYPES = ("minecraft:all_of", "minecraft:clock_time", "minecraft:difficulty",
             "minecraft:function", "minecraft:game_rules",
             "minecraft:timeline_attributes", "minecraft:weather")
JAR_WEATHERS = ("clear", "rain", "thunder")

#: What each environment sets apart from the bench (DESIGN 2.2's table).
DIFFERS = {
    "bench": ({}, 6000),
    "night_spawn": ({"minecraft:spawn_mobs": True, "minecraft:spawn_monsters": True},
                    18000),
    "noon_spawn": ({"minecraft:spawn_mobs": True, "minecraft:spawn_monsters": True},
                   6000),
    "turning": ({"minecraft:advance_time": True}, 12000),
    "ticking": ({"minecraft:random_tick_speed": 3}, 6000),
    "no_conversion": ({"minecraft:water_source_conversion": False}, 6000),
}


def codec_faults(definition, where="definition") -> list:
    """Every way ``definition`` is not what the jar's codecs read: a type
    the dispatch does not register, a field missing or more than the type
    reads, a rule the jar does not register or of another kind, a clock
    that is not the overworld's or a time below 0, a weather that is no
    ``Type``. Kinds by JSON: a boolean is ``true`` or ``false`` and an
    integer a number that is no boolean."""
    if not isinstance(definition, dict):
        return [f"{where}: {definition!r} is no object"]
    kind = definition.get("type")
    if kind not in JAR_TYPES:
        return [f"{where}: type {kind!r} is none the codec registers"]
    fields = {"minecraft:all_of": {"definitions"}, "minecraft:game_rules": {"rules"},
              "minecraft:clock_time": {"clock", "time"},
              "minecraft:weather": {"weather"}}.get(kind)
    if fields is None:
        return [f"{where}: type {kind} is one this harness does not write"]
    given = set(definition) - {"type"}
    if given != fields:
        return [f"{where}: {kind} reads {sorted(fields)}, given {sorted(given)}"]
    faults = []
    if kind == "minecraft:all_of":
        if not isinstance(definition["definitions"], list) or not definition["definitions"]:
            return [f"{where}: all_of's definitions is no list of them"]
        for index, inner in enumerate(definition["definitions"]):
            faults += codec_faults(inner, f"{where}.definitions[{index}]")
    elif kind == "minecraft:game_rules":
        rules = definition["rules"]
        if not isinstance(rules, dict):
            return [f"{where}: rules is no object"]
        for rule, value in rules.items():
            known = JAR_RULES.get(rule)
            if known is None:
                faults.append(f"{where}: {rule} is no rule of the jar's")
            elif known[0] == "bool" and type(value) is not bool:
                faults.append(f"{where}: {rule} is a boolean, given {value!r}")
            elif known[0] == "int" and (type(value) is not int or value < known[2]):
                faults.append(f"{where}: {rule} is an integer of at least {known[2]}, "
                              f"given {value!r}")
    elif kind == "minecraft:clock_time":
        if definition["clock"] != "minecraft:overworld":
            faults.append(f"{where}: clock {definition['clock']!r}")
        time = definition["time"]
        if type(time) is not int or time < 0:
            faults.append(f"{where}: time {time!r} is no whole number of at least 0")
    elif definition["weather"] not in JAR_WEATHERS:
        faults.append(f"{where}: weather {definition['weather']!r}")
    return faults


def canned_input() -> dict:
    with open(os.path.join(CANNED, "in", "canned.json"), encoding="utf-8") as handle:
        return json.load(handle)


def canned_case(**extra) -> gh.CopiesCase:
    """The canned run's case, rebuilt from its own input and structure."""
    given = canned_input()
    structure = Schematic.load(os.path.join(
        CANNED, "pack", gh.PACK, "data", gh.NAMESPACE, "structure", "canned.nbt"))
    return gh.CopiesCase(id=given["id"], structure=structure, steps=given["steps"],
                         runs=given["runs"], environment="heaton_voxel:bench_0",
                         await_seconds=given["await_seconds"], **extra)


def tree(directory: str) -> dict:
    """Every file under ``directory``, by its path from there, as bytes."""
    found = {}
    for root, _dirs, files in os.walk(directory):
        for name in files:
            path = os.path.join(root, name)
            with open(path, "rb") as handle:
                found[os.path.relpath(path, directory).replace(os.sep, "/")] = handle.read()
    return found


def input_bytes(case) -> bytes:
    """The input ``game_harness.run`` writes of ``case``, as it writes it."""
    with tempfile.TemporaryDirectory() as scratch:
        path = os.path.join(scratch, f"{case.id}.json")
        with open(path, "w", encoding="utf-8", newline="\n") as handle:
            json.dump(case.scenario(), handle)
        with open(path, "rb") as handle:
            return handle.read()


def unzipped(path: str, data: bytes) -> bytes:
    """A pack file's bytes as they are held: a structure ``.nbt`` by what
    it compresses, since a gzip's header and stream move with the Python
    version that wrote them (CLAUDE.md, of the flyers' schematic pins: 3.14
    writes another OS byte than 3.12), and every other file as written."""
    return gzip.decompress(data) if path.endswith(".nbt") else data


class CannedTests(unittest.TestCase):
    """A case with no plan and no dimension writes what the canned run's
    case wrote: its pack, file for file and byte for byte (its pack format,
    the game's, given as that run's; a structure by the bytes its gzip
    holds), and its nine-key input."""

    def test_the_pack_is_the_canned_runs_byte_for_byte(self):
        with tempfile.TemporaryDirectory() as scratch:
            packs = gh.write_pack(scratch, [canned_case()],
                                  {"pack_version": {"data_major": CANNED_PACK_FORMAT}})
            written = tree(packs)
        committed = tree(os.path.join(CANNED, "pack"))
        self.assertEqual(sorted(written), sorted(committed))
        for path in committed:
            with self.subTest(path=path):
                self.assertEqual(unzipped(path, written[path]),
                                 unzipped(path, committed[path]))

    def test_the_input_is_the_canned_runs_nine_keys_byte_for_byte(self):
        case = canned_case()
        self.assertEqual(list(case.scenario()), NINE)
        with open(os.path.join(CANNED, "in", "canned.json"), "rb") as handle:
            self.assertEqual(input_bytes(case), handle.read())

    def test_a_plan_of_defaults_writes_the_same_input(self):
        case = canned_case(plan={"entities": False, "reach": 0, "explosive": False,
                                 "clock": False})
        with open(os.path.join(CANNED, "in", "canned.json"), "rb") as handle:
            self.assertEqual(input_bytes(case), handle.read())

    def test_the_instance_is_seven_keys(self):
        instance = canned_case().instance()
        self.assertEqual(list(instance), SEVEN)
        self.assertEqual(instance, gh.token_instance("canned", "heaton_voxel:bench_0"))


class InstanceTests(unittest.TestCase):
    def test_a_dimension_given_is_written_last_and_only_then(self):
        plain = gh.token_instance("x", "heaton_voxel:bench_0")
        self.assertEqual(list(plain), SEVEN)
        self.assertEqual(gh.token_instance("x", "heaton_voxel:bench_0", None), plain)
        nether = gh.token_instance("x", "heaton_voxel:bench_0", "minecraft:the_nether")
        self.assertEqual(list(nether), SEVEN + ["dimension"])
        self.assertEqual(nether["dimension"], "minecraft:the_nether")
        self.assertEqual({k: v for k, v in nether.items() if k != "dimension"}, plain)

    def test_a_case_in_another_dimension_names_it_in_its_instance_alone(self):
        case = canned_case(dimension="minecraft:the_nether")
        self.assertEqual(case.instance()["dimension"], "minecraft:the_nether")
        self.assertEqual(list(case.scenario()), NINE)
        with tempfile.TemporaryDirectory() as scratch:
            packs = gh.write_pack(scratch, [case], {"pack_version": {"data_major": 1}})
            path = os.path.join(packs, gh.PACK, "data", gh.NAMESPACE, "test_instance",
                                "canned.json")
            with open(path, encoding="utf-8") as handle:
                self.assertEqual(json.load(handle)["dimension"], "minecraft:the_nether")

    def test_the_overworld_named_and_a_bad_id_are_refused(self):
        with self.assertRaisesRegex(ValueError, "the runner's default: give None"):
            canned_case(dimension="minecraft:overworld")
        for bad in ("the_nether", "Minecraft:the_nether", "", 7):
            with self.subTest(dimension=bad):
                with self.assertRaisesRegex(ValueError, "is no namespaced id"):
                    canned_case(dimension=bad)

    def test_the_other_cases_keep_their_seven_keys(self):
        for case in (gh.CalibrationCase(id="c", clusters=[], players=[],
                                        environment="heaton_voxel:calibrate"),
                     gh.SweepCase(id="s", kind="entities", cases=[],
                                  environment="heaton_voxel:contents")):
            with self.subTest(case=case.id):
                self.assertEqual(list(case.instance()), SEVEN)


class PlanTests(unittest.TestCase):
    def test_the_fields_are_the_drivers_four_with_its_defaults(self):
        self.assertEqual(dict(gh.PLAN_FIELDS), {"entities": False, "reach": 0,
                                                "explosive": False, "clock": False})
        self.assertEqual(gh.MAX_REACH, 192)
        with open(gh.BENCH_JAVA, encoding="utf-8") as handle:
            driver = handle.read()
        self.assertIn('int planReach = integer(json, "reach", 0, 192, 0);', driver)
        for name in ("entities", "explosive", "clock"):
            self.assertIn(f'flag(json, "{name}")', driver)

    def test_a_plan_is_merged_after_the_steps_in_the_fields_order(self):
        case = canned_case(plan={"clock": True, "reach": 128, "entities": True})
        data = case.scenario()
        self.assertEqual(list(data), NINE + ["entities", "reach", "clock"])
        self.assertEqual((data["entities"], data["reach"], data["clock"]), (True, 128, True))
        explosive = canned_case(plan={"explosive": True, "entities": True}).scenario()
        self.assertEqual(list(explosive), NINE + ["entities", "explosive"])

    def test_a_field_at_its_default_is_not_written(self):
        data = canned_case(plan={"entities": True, "reach": 0, "clock": False}).scenario()
        self.assertEqual(list(data), NINE + ["entities"])

    def test_each_case_has_a_plan_of_its_own(self):
        one, two = canned_case(), canned_case()
        one.plan["entities"] = True
        self.assertEqual(two.plan, {})
        self.assertEqual(list(two.scenario()), NINE)

    def test_what_the_driver_would_refuse_is_refused_first(self):
        for plan, words in (
                ({"leaves": ["zombie"]}, "reads no plan field 'leaves'"),
                ({"environment": "turning"}, "reads no plan field 'environment'"),
                ({"entities": 1}, "entities is true or false"),
                ({"clock": "true"}, "clock is true or false"),
                ({"reach": 193}, "reach is a whole number from 0 to 192"),
                ({"reach": -1}, "reach is a whole number"),
                ({"reach": True}, "reach is a whole number"),
                ({"reach": 2.0}, "reach is a whole number"),
                ({"explosive": True}, "explosive is true and entities is not"),
                ({"explosive": True, "entities": False}, "explosive is true and entities")):
            with self.subTest(plan=plan):
                with self.assertRaisesRegex(ValueError, words):
                    canned_case(plan=plan)
        with self.assertRaisesRegex(ValueError, "a plan is a dict"):
            canned_case(plan=[("entities", True)])

    def test_a_plan_changed_after_the_case_is_held_again(self):
        case = canned_case()
        case.plan["reach"] = 500
        with self.assertRaisesRegex(ValueError, "reach is a whole number"):
            case.scenario()


class EnvironmentTests(unittest.TestCase):
    def test_the_names_are_the_scenarios_in_its_order(self):
        self.assertEqual(tuple(gh.ENVIRONMENTS), scenario.ENVIRONMENT_NAMES)

    def test_each_differs_from_the_bench_as_the_design_says(self):
        self.assertEqual(set(gh.ENVIRONMENTS), set(DIFFERS))
        for name, (changes, clock) in DIFFERS.items():
            with self.subTest(environment=name):
                rules, at, weather = gh.ENVIRONMENTS[name]
                self.assertEqual(dict(rules), {**gh.BENCH_RULES, **changes})
                self.assertEqual(list(rules)[:len(gh.BENCH_RULES)], list(gh.BENCH_RULES))
                self.assertEqual((at, weather), (clock, "clear"))

    def test_the_bench_is_today_s_definition_and_text(self):
        self.assertEqual(gh.named_environment("bench"), gh.environment_definition())
        path = os.path.join(CANNED, "pack", gh.PACK, "data", gh.NAMESPACE,
                            "test_environment", "bench_0.json")
        with open(path, "rb") as handle:
            committed = handle.read()
        self.assertEqual(json.dumps(gh.named_environment("bench"), indent=1).encode(),
                         committed)

    def test_each_definition_reads_as_the_jars_codecs_read_one(self):
        for name in gh.ENVIRONMENTS:
            with self.subTest(environment=name):
                self.assertEqual(codec_faults(gh.named_environment(name)), [])

    def test_the_codec_check_finds_what_the_jar_would_refuse(self):
        good = gh.named_environment("ticking")
        for broken, words in (
                ({**good, "type": "minecraft:any_of"}, "none the codec registers"),
                (gh.environment_definition(rules={"minecraft:random_tick_speed": -1}),
                 "integer of at least 0"),
                (gh.environment_definition(rules={"minecraft:spawn_mobs": 1}), "a boolean"),
                (gh.environment_definition(rules={"minecraft:spawn_mob": True}), "no rule"),
                (gh.environment_definition(clock_time=-5), "no whole number"),
                (gh.environment_definition(weather="snow"), "weather 'snow'")):
            with self.subTest(words=words):
                self.assertTrue(any(words in fault for fault in codec_faults(broken)),
                                codec_faults(broken))

    def test_the_defaults_are_the_jars_for_every_rule_an_environment_sets(self):
        named = {rule for environment in gh.ENVIRONMENTS.values() for rule in environment.rules}
        self.assertEqual(set(gh.RULE_DEFAULTS), named)
        for rule, default in gh.RULE_DEFAULTS.items():
            with self.subTest(rule=rule):
                self.assertEqual(default, JAR_RULES[rule][1])
                self.assertIs(type(default), bool if JAR_RULES[rule][0] == "bool" else int)

    def test_the_tables_cannot_be_edited_in_place(self):
        with self.assertRaises(TypeError):
            gh.ENVIRONMENTS["bench"] = gh.ENVIRONMENTS["ticking"]
        with self.assertRaises(TypeError):
            gh.ENVIRONMENTS["bench"].rules["minecraft:spawn_mobs"] = True
        definition = gh.named_environment("night_spawn")
        definition["definitions"][0]["rules"]["minecraft:spawn_mobs"] = False
        self.assertIs(gh.ENVIRONMENTS["night_spawn"].rules["minecraft:spawn_mobs"], True)

    def test_a_name_it_does_not_hold_is_refused(self):
        with self.assertRaisesRegex(ValueError, "environment 'nights'"):
            gh.named_environment("nights")


class PackEnvironmentTests(unittest.TestCase):
    def case(self, environment):
        return gh.CopiesCase(id="c", structure=None, steps=[], runs=[],
                             environment=environment)

    def test_a_definition_given_by_name_is_that_environments(self):
        definitions = gh.pack_environments(
            [self.case("heaton_voxel:night_spawn_3")],
            {"heaton_voxel:night_spawn_3": "night_spawn",
             "heaton_voxel:ticking_the_nether_4": "ticking",
             "heaton_voxel:mine": gh.environment_definition(clock_time=1)})
        self.assertEqual(definitions["heaton_voxel:night_spawn_3"],
                         gh.named_environment("night_spawn"))
        self.assertEqual(definitions["heaton_voxel:ticking_the_nether_4"],
                         gh.named_environment("ticking"))
        self.assertEqual(definitions["heaton_voxel:mine"]["definitions"][1]["time"], 1)

    def test_a_bench_batch_nobody_defined_is_the_benchs_as_ever(self):
        for name in ("heaton_voxel:bench_0", "heaton_voxel:bench_the_nether_2",
                     "heaton_voxel:calibrate", "heaton_voxel:contents",
                     "heaton_voxel:tickingly_0"):
            with self.subTest(environment=name):
                self.assertEqual(gh.pack_environments([self.case(name)]),
                                 {name: gh.environment_definition()})
        self.assertEqual(gh.pack_environments([self.case("minecraft:default")]), {})

    def test_another_environments_batch_nobody_defined_is_refused(self):
        for name, named in (("heaton_voxel:night_spawn_3", "night_spawn"),
                            ("heaton_voxel:turning", "turning"),
                            ("heaton_voxel:no_conversion_the_end_1", "no_conversion"),
                            ("heaton_voxel:noon_spawn_0", "noon_spawn")):
            with self.subTest(environment=name):
                with self.assertRaisesRegex(ValueError, f"is a batch of {named}, and "
                                                        f"nobody defined it"):
                    gh.pack_environments([self.case(name)])

    def test_a_name_or_a_definition_of_no_kind_is_refused(self):
        with self.assertRaisesRegex(ValueError, "environment 'heaton_voxel:x_0': "
                                                "environment 'storm'"):
            gh.pack_environments([], {"heaton_voxel:x_0": "storm"})
        with self.assertRaisesRegex(ValueError, "a definition or the name of one"):
            gh.pack_environments([], {"heaton_voxel:x_0": ["bench"]})
        with self.assertRaisesRegex(ValueError, "a pack defines heaton_voxel:<name> only"):
            gh.pack_environments([], {"minecraft:x": "bench"})
        for given in ("bench", "ticking"):
            with self.subTest(given=given), self.assertRaisesRegex(
                    ValueError, "environment 'heaton_voxel:night_spawn_3' is a batch "
                                f"of night_spawn, given as '{given}'"):
                gh.pack_environments([], {"heaton_voxel:night_spawn_3": given})
        # Its own name is taken, and a definition given whole is the caller's.
        self.assertEqual(gh.pack_environments([], {"heaton_voxel:night_spawn_3": "night_spawn"}),
                         {"heaton_voxel:night_spawn_3": gh.named_environment("night_spawn")})
        bench = gh.environment_definition()
        self.assertEqual(gh.pack_environments([], {"heaton_voxel:night_spawn_3": bench}),
                         {"heaton_voxel:night_spawn_3": bench})

    def test_the_pack_writes_each_named_definition(self):
        cases = [canned_case(), self.case("heaton_voxel:night_spawn_1")]
        with tempfile.TemporaryDirectory() as scratch:
            packs = gh.write_pack(scratch, [cases[0]] + [cases[1]],
                                  {"pack_version": {"data_major": 1}},
                                  {"heaton_voxel:night_spawn_1": "night_spawn"})
            directory = os.path.join(packs, gh.PACK, "data", gh.NAMESPACE, "test_environment")
            self.assertEqual(sorted(os.listdir(directory)), ["bench_0.json",
                                                             "night_spawn_1.json"])
            with open(os.path.join(directory, "night_spawn_1.json"), encoding="utf-8") as handle:
                self.assertEqual(json.load(handle), gh.named_environment("night_spawn"))


class DocstringTests(unittest.TestCase):
    def test_the_stimuli_are_the_drivers(self):
        """The module docstring names as stimuli the ops whose methods set a
        copy's last stimulus in the driver, and no other."""
        with open(gh.BENCH_JAVA, encoding="utf-8") as handle:
            driver = handle.read()
        named = {"placeBlock": "place", "use": "use", "pulse": "pulse", "drop": "drop",
                 "put": "put", "time": "time", "randomTick": "random_tick",
                 "discard": "discard", "spawn": "spawn", "hurt": "hurt",
                 "useItem": "use_item", "ride": "ride", "raid": "raid",
                 "fillBiome": "biome", "addStructure": "structure"}
        found = set()
        for method in re.finditer(r"\n        void (\w+)\(JsonObject step, long now"
                                  r"(?:, boolean press)?\) \{", driver):
            end = driver.find("\n        }\n", method.end())
            if "copy.lastStimulus = now;" in driver[method.end():end]:
                found.add(named.get(method.group(1), method.group(1)))
        found.add("press")  # use(step, now, true)
        start = gh.__doc__.index("``use``, ``press``, ``pulse``")
        sentence = gh.__doc__[start:gh.__doc__.index("counts its window", start)]
        stimuli = sentence[:sentence.index("(``player``")]
        self.assertEqual(set(re.findall(r"``([a-z_]+)``", stimuli)), found)


if __name__ == "__main__":
    unittest.main()
