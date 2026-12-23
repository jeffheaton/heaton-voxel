"""The bench's own cases for carts, entities, mobs and TNT, then the
player, the world, the environments and the clock (``tools/bench_cases.py``,
the H1 design's section 3, ``entity_identity`` to ``format4_entities``):
each builds at 26.4's DataVersion, each rule a layout of its own, each
scenario what the bench takes and what its row of the table says it is.
Nothing here starts the game."""
from __future__ import annotations

import ast
import importlib
import os
import sys
import unittest
from functools import partial

_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_TOOLS = os.path.join(_REPO, "tools")
if _TOOLS not in sys.path:
    sys.path.insert(0, _TOOLS)

from heaton_voxel.blocks import BlockState  # noqa: E402
from heaton_voxel.craft import blockinfo, iteminfo  # noqa: E402
from heaton_voxel.craft.build.machines import scenario as sc  # noqa: E402
from heaton_voxel.craft.contents import ENTITY_KINDS  # noqa: E402
from heaton_voxel.nbt import NBTError  # noqa: E402
from heaton_voxel.snbt import parse_snbt  # noqa: E402

DATA_VERSION = 5141

#: The design's table, in its order: each rule, whether it has a twin,
#: and whether its scenario is an entities one (the "Plan" column).
TABLE = (
    ("entity_identity", True, True), ("entities_snapshot", True, True),
    ("entity_count", True, True), ("free_will", True, True),
    ("entity_holds", True, True), ("count_range", True, False),
    ("grow_until_state", True, False), ("still_entities", True, True),
    ("spawn", True, True), ("spawn_rebase", True, True), ("brain_read", True, True),
    ("entity_sample", True, True), ("window", True, False), ("discard", True, True),
    ("fuse_guard", False, True), ("escape", True, True), ("discard_reach", False, True),
    ("tnt_duplication", True, True),
    ("player_near", True, True), ("mob_alone", True, True), ("player_hurt", True, True),
    ("player_use", True, True), ("player_bucket", True, True),
    ("player_ride", False, True), ("player_effect", True, True), ("raid", True, True),
    ("place", True, False), ("place_fluid", True, False),
    ("env_no_conversion", True, False), ("biome", True, False),
    ("biome_box", True, False), ("nether_copy", True, False),
    ("env_night_spawn", True, True), ("env_turning", True, False),
    ("clock_wait", True, False), ("long_step", False, False), ("structure", True, True),
    ("format4_entities", False, False),
)
POSITIONAL = {"count_range", "count_range_twin", "tnt_duplication",
              "tnt_duplication_twin"}
EXPLOSIVE = {"discard", "discard_twin", "fuse_guard", "tnt_duplication",
             "tnt_duplication_twin"}
REACHING = {"entity_identity": 2, "entity_identity_twin": 2, "entity_sample": 2,
            "entity_sample_twin": 2, "discard_reach": 8, "mob_alone_twin": 144,
            "player_ride": 8, "raid": 110, "raid_twin": 110, "biome_box": 32,
            "biome_box_twin": 32, "env_night_spawn": 128, "env_night_spawn_twin": 128,
            "structure": 176, "structure_twin": 176}
#: Each case's environment and dimension where it is not the bench's own
#: and the overworld: the twin of an environment's row runs in ``bench``.
ENVIRONMENTS = {"env_no_conversion": "no_conversion", "env_night_spawn": "night_spawn",
                "env_turning": "turning", "clock_wait": "turning",
                "structure": "night_spawn", "structure_twin": "night_spawn"}
NETHER = "minecraft:the_nether"
DIMENSIONS = {"nether_copy": NETHER, "nether_copy_twin": NETHER, "structure": NETHER,
              "structure_twin": NETHER}
#: What each case's machine makes that the end sweep may find fresh.
_RAID_LEAVES = ("#minecraft:raiders", "minecraft:arrow", "minecraft:iron_golem",
                "minecraft:item")
_FORTRESS_LEAVES = ("category:monster", "minecraft:arrow", "minecraft:small_fireball",
                    "minecraft:chicken")
_HURT_LEAVES = ("minecraft:experience_orb", "minecraft:item")
#: A zombie the game finalizes may come riding a chicken it makes for it
#: (Zombie.finalizeSpawn, javap 26.4): a fresh entity every case that lets
#: the game make zombies names.
_ZOMBIES = ("minecraft:zombie", "minecraft:chicken")
LEAVES = {"player_near": _ZOMBIES, "player_near_twin": _ZOMBIES,
          "player_hurt": _HURT_LEAVES, "player_hurt_twin": _HURT_LEAVES,
          "raid": _RAID_LEAVES, "raid_twin": _RAID_LEAVES,
          "env_night_spawn": ("category:monster", "minecraft:bat", "minecraft:chicken"),
          "env_night_spawn_twin": ("category:monster", "minecraft:bat", "minecraft:chicken"),
          "structure": _FORTRESS_LEAVES, "structure_twin": _FORTRESS_LEAVES}
#: The cases that stand the copy's player.
PLAYERS = {"player_near", "player_near_twin", "mob_alone_twin", "player_hurt",
           "player_hurt_twin", "player_use", "player_use_twin", "player_bucket",
           "player_bucket_twin", "player_ride", "player_effect", "player_effect_twin",
           "raid", "raid_twin", "env_night_spawn", "env_night_spawn_twin", "structure",
           "structure_twin"}
#: The scenarios that read the clock, each opening with its SetTime.
TURNING = {"env_turning", "clock_wait", "clock_wait_twin"}
#: The one monster a Spawn makes not persistent, on purpose (DESIGN 1.3).
NOT_PERSISTENT = {"bench.mob_alone"}
#: The mobs a playerless case may spawn without persistence: those the game
#: never takes away for want of a player (``Mob.checkDespawn`` leaves an
#: animal and a villager). Any other spawn must be persistent, so a monster
#: no list names is held to it too.
NEVER_DESPAWN = {"minecraft:pig", "minecraft:villager"}
#: The rows held out of ``builds()`` (``bench_cases.HELD``): none, since
#: ``Follow`` judges what it records and ``brain_read`` went back in.
HELD: set = set()
#: What ``brain_read``'s follow must show (the design's row: live memory
#: ``nearest_hostile`` present, flag ``panic``, within 100).
BRAIN_EXPECT = {"minecraft:nearest_hostile": True, "panic": True}


def _load():
    return importlib.import_module("bench_cases")


def _plain(pm):
    def plain(rule, layout, scenario, *, expect="pass", frames=pm.FRAMES):
        return (rule, frames, partial(pm._compiled, rule, layout, scenario, expect, frames))
    return plain


class _Built:
    """Every case of this segment's rows built once a process: those
    ``builds()`` gives (another segment's rows after them left out) and,
    apart, those it holds back."""
    cases = None
    held_cases = None

    @classmethod
    def _make(cls):
        pm = importlib.import_module("probe_machines")
        bc = _load()
        ours = {"bench." + name for name in _expected_names(held=True)}
        cls.cases = {rule: (frames, build())
                     for rule, frames, build in bc.builds(DATA_VERSION, _plain(pm))
                     if rule in ours}
        cls.held_cases = {rule: (frames, build())
                          for rule, frames, build in bc.held_builds(DATA_VERSION,
                                                                    _plain(pm))}

    @classmethod
    def get(cls):
        """The cases ``builds()`` gives."""
        if cls.cases is None:
            cls._make()
        return cls.cases

    @classmethod
    def held(cls):
        """The cases it holds back."""
        if cls.held_cases is None:
            cls._make()
        return cls.held_cases

    @classmethod
    def every(cls):
        """Both, in the table's order."""
        both = {**cls.get(), **cls.held()}
        return {"bench." + name: both["bench." + name]
                for name in _expected_names(held=True)}


def _name(rule):
    return rule[len("bench."):]


def _expected_names(held=False):
    """The table's cases in its order, each rule then its twin; the rows
    held back left out unless ``held``."""
    names = []
    for rule, twin, _ in TABLE:
        if rule in HELD and not held:
            continue
        names.append(rule)
        if twin:
            names.append(rule + "_twin")
    return names


def _bare(rule, layout, scenario, *, expect="pass", frames=None):
    return (rule, frames, lambda: layout())


class BuildsTests(unittest.TestCase):
    def test_the_rows_in_table_order_each_rule_then_its_twin(self):
        """``builds()`` is the table's 71 cases, 38 rules and 33 twins, in
        its order, each rule followed by its twin, the held ones left out."""
        bc = _load()
        names = [_name(rule) for rule, _, _ in bc.builds(DATA_VERSION, _bare)]
        ours = _expected_names()
        self.assertEqual(names, ours)
        self.assertEqual(len(ours), 71)
        self.assertEqual(sum(not n.endswith("_twin") for n in ours), 38)
        self.assertEqual(sum(n.endswith("_twin") for n in ours), 33)
        self.assertEqual(list(_Built.get()), ["bench." + name for name in ours])
        self.assertEqual([(rule, twin) for rule, twin, _ in TABLE], list(bc.ROWS))

    def test_no_row_is_held(self):
        """``HELD`` is empty, and each reason it ever gives is words."""
        bc = _load()
        self.assertEqual(set(bc.HELD), HELD)
        for reason in bc.HELD.values():
            self.assertIsInstance(reason, str)
            self.assertTrue(reason)
        held = [_name(rule) for rule, _, _ in bc.held_builds(DATA_VERSION, _bare)]
        self.assertEqual(held, [])

    def test_brain_reads_follow_judges_the_memory_and_the_flag(self):
        """brain_read was held until ``Follow`` judged what it records: now
        rule and twin follow the villager with ``expect`` saying each bit
        must come on, so the glazed twin, which sees nothing, fails."""
        self.assertIn("expect", sc.Follow._fields)
        for rule in ("bench.brain_read", "bench.brain_read_twin"):
            with self.subTest(rule=rule):
                case = _Built.get()[rule][1][0]
                (follow,) = [step for step in case.scenario.steps
                             if isinstance(step, sc.Follow)]
                self.assertEqual(follow.key, "spawned:villager")
                self.assertEqual(follow.brain, ("minecraft:nearest_hostile",))
                self.assertEqual(follow.flags, ("panic",))
                self.assertEqual((follow.every, follow.ticks), (5, 100))
                self.assertEqual(follow.expect, BRAIN_EXPECT)

    def test_builds_without_building(self):
        """The tuples come back without any layout made: a build is a
        callable, made only when its rule is built."""
        bc = _load()
        made = []

        def plain(rule, layout, scenario, *, expect="pass", frames=None):
            made.append(rule)
            return (rule, frames, lambda: layout())
        out = bc.builds(DATA_VERSION, plain) + bc.held_builds(DATA_VERSION, plain)
        self.assertGreaterEqual(len(out), 34)
        for rule, frames, build in out:
            self.assertTrue(callable(build))

    def test_every_case_builds_at_26_4_facing_south_alone(self):
        for rule, (frames, cases) in _Built.every().items():
            with self.subTest(rule=rule):
                self.assertEqual(tuple(frames), (("south", False),))
                self.assertEqual(len(cases), 1)
                case = cases[0]
                self.assertEqual((case.facing, case.mirrored), ("south", False))
                self.assertEqual(case.layout.data_version, DATA_VERSION)

    def test_twins_expect_a_fail_and_fuse_guard_too(self):
        for rule, (_, cases) in _Built.every().items():
            name = _name(rule)
            want = "fail" if name.endswith("_twin") or name == "fuse_guard" else "pass"
            with self.subTest(rule=rule):
                self.assertEqual(cases[0].expect, want)

    def test_probe_machines_is_imported_only_inside_functions(self):
        path = os.path.join(_TOOLS, "bench_cases.py")
        with open(path, encoding="utf-8") as handle:
            tree = ast.parse(handle.read())
        for node in tree.body:
            if isinstance(node, ast.Import):
                self.assertNotIn("probe_machines", [a.name for a in node.names])
            if isinstance(node, ast.ImportFrom):
                self.assertNotEqual(node.module, "probe_machines")


class PinTests(unittest.TestCase):
    def test_every_rules_pin_differs_from_every_other(self):
        pins = {}
        for rule, (_, cases) in _Built.every().items():
            pin = cases[0].pin
            self.assertNotIn(pin, pins, f"{rule} shares its layout with {pins.get(pin)}")
            pins[pin] = rule

    def test_no_pin_is_a_committed_bench_rules(self):
        pm = importlib.import_module("probe_machines")
        ours = set(_Built.every())
        theirs = {}
        for rule, frames, build in pm._self_test_builds(DATA_VERSION):
            if rule in ours:
                continue
            for case in build():
                theirs[case.pin] = rule
        for rule, (_, cases) in _Built.every().items():
            with self.subTest(rule=rule):
                self.assertNotIn(cases[0].pin, theirs)


class ScenarioTests(unittest.TestCase):
    def test_every_scenario_passes_the_rest_rule_and_stays_inside(self):
        for rule, (_, cases) in _Built.every().items():
            case = cases[0]
            with self.subTest(rule=rule):
                sc._at_rest_rule("bench", case.expect, case.local, rule)
                sc._inside_steps(case.local, case.layout.size, rule)
                sc._inside_steps(case.scenario, case.layout.size, rule)

    def test_entities_are_derived_as_the_table_says(self):
        table = {}
        for rule, twin, entities in TABLE:
            table[rule] = entities
            if twin:
                table[rule + "_twin"] = entities
        for rule, (_, cases) in _Built.every().items():
            with self.subTest(rule=rule):
                self.assertIs(cases[0].scenario.entities, table[_name(rule)])

    def test_plans(self):
        for rule, (_, cases) in _Built.every().items():
            name = _name(rule)
            plan = cases[0].scenario.plan
            with self.subTest(rule=rule):
                self.assertEqual(plan.environment, ENVIRONMENTS.get(name, "bench"))
                self.assertEqual(plan.dimension,
                                 DIMENSIONS.get(name, "minecraft:overworld"))
                self.assertIs(plan.explosive, name in EXPLOSIVE)
                self.assertEqual(plan.reach, REACHING.get(name, 0))
                self.assertEqual(plan.leaves, tuple(sorted(LEAVES.get(name, ()))))
                trips = {"fuse_guard": ("fuse_guard",), "escape_twin": ("escaped",)}
                self.assertEqual(plan.trips, trips.get(name, ()))
                self.assertEqual(cases[0].scenario.players, int(name in PLAYERS))

    def test_no_wait_for_a_resting_cart_holds_where_it_starts(self):
        """A condition that waits for a placed entity to rest in a box is
        checked in the call of the step before it, before the entity has
        ticked: a box round the entity's own cell holds at once, so it
        proves no ride."""
        for rule, (_, cases) in _Built.every().items():
            for step in cases[0].scenario.steps:
                if not isinstance(step, sc.Present) or not step.within:
                    continue
                where = step.where or {}
                key = where.get("key", "")
                if not key.startswith("placed:") or not where.get("resting"):
                    continue
                cell = tuple(int(v) for v in key.split(":")[1].split(","))
                inside = all(lo <= c <= hi for lo, c, hi in zip(step.low, cell, step.high))
                with self.subTest(rule=rule, step=repr(step)):
                    self.assertFalse(inside)

    def test_nothing_is_asked_at_once_straight_after_a_growth(self):
        """A ``Grow`` ticks its box only from the tick after its step, so a
        check read at once after it, with no wait between, reads the box as
        laid: ``bench.grow_until_state``'s ripe wart, asked so, failed in
        every copy of the pilot's ``P-bench`` at age 0. A check after a
        growth carries a window, or a wait stands before it."""
        checks = (sc._StateCheck, sc._CountStep, sc._BoxStep)
        waits = (sc.Wait, sc.WaitUntil, sc.Still)
        grown = 0
        for rule, (_, cases) in _Built.every().items():
            steps = cases[0].scenario.steps
            for n, step in enumerate(steps):
                if not isinstance(step, sc.Grow):
                    continue
                grown += 1
                for after in steps[n + 1:]:
                    if isinstance(after, waits) or getattr(after, "within", 0):
                        break
                    with self.subTest(rule=rule, step=repr(after)):
                        self.assertNotIsInstance(after, checks)
        self.assertGreater(grown, 0)

    def test_count_ranges_drops_are_capped(self):
        """The wart's cell and the gutter beside it are glazed over, so no
        drop comes down on the glass round them."""
        for rule in ("bench.count_range", "bench.count_range_twin"):
            layout = _Built.get()[rule][1][0].layout
            for x in (1, 2):
                with self.subTest(rule=rule, x=x):
                    self.assertEqual(layout.get_block(x, 4, 1).name, "minecraft:glass")

    def test_escape_asks_the_cart_rests_only_after_a_wait(self):
        """A Present straight after the press can hold before the cart has
        ridden; escape waits first, as its twin does."""
        steps = _Built.get()["bench.escape"][1][0].local.steps
        kinds = [type(step).__name__ for step in steps]
        self.assertEqual(kinds, ["Press", "Wait", "Present"])
        self.assertGreaterEqual(steps[1].ticks, 200)

    def test_tnt_duplication_is_never_woken(self):
        for rule in ("bench.tnt_duplication", "bench.tnt_duplication_twin"):
            steps = _Built.get()[rule][1][0].local.steps
            self.assertFalse(any(isinstance(step, sc.Wake) for step in steps))

    def test_every_key_a_step_names_is_bound(self):
        """A placed key names a layout entity of its type in its cell; a
        spawned key a spawn before it (which ``Scenario`` holds)."""
        for rule, (_, cases) in _Built.every().items():
            case = cases[0]
            placed = set()
            for tag in sc.layout_entities(case.layout):
                kind = str(tag["id"])
                pos = [float(v) for v in tag["Pos"]]
                cell = tuple(int(v // 1) for v in pos)
                placed.add(f"placed:{cell[0]},{cell[1]},{cell[2]}:{kind}")
            for step in case.scenario.steps:
                for key in step.keys():
                    if key.startswith("placed:"):
                        with self.subTest(rule=rule, key=key):
                            self.assertIn(key, placed)


class ContainmentTests(unittest.TestCase):
    def test_explosive_cases_are_planned_so_and_walled_in_obsidian(self):
        for rule, (_, cases) in _Built.every().items():
            case = cases[0]
            name = _name(rule)
            with self.subTest(rule=rule):
                self.assertIs(case.scenario.plan.explosive, name in EXPLOSIVE)
                if name not in EXPLOSIVE:
                    continue
                layout = case.layout
                width, height, length = layout.size
                for x in range(width):
                    for y in range(height):
                        for z in range(length):
                            if (x in (0, width - 1) or y in (0, height - 1)
                                    or z in (0, length - 1)):
                                self.assertEqual(layout.get_block(x, y, z).name,
                                                 "minecraft:obsidian", (x, y, z))

    def test_only_the_explosive_cases_hold_tnt(self):
        for rule, (_, cases) in _Built.every().items():
            layout = cases[0].layout
            held = {state.name for state in layout.histogram()}
            with self.subTest(rule=rule):
                if "minecraft:tnt" in held:
                    self.assertIn(_name(rule), EXPLOSIVE)

    def test_no_layout_holds_a_mob(self):
        for rule, (_, cases) in _Built.every().items():
            for tag in sc.layout_entities(cases[0].layout):
                with self.subTest(rule=rule, entity=str(tag["id"])):
                    self.assertIn(str(tag["id"]), ENTITY_KINDS)

    def test_every_monster_of_a_playerless_case_is_persistent(self):
        for rule, (_, cases) in _Built.every().items():
            scenario = cases[0].scenario
            if scenario.players or rule in NOT_PERSISTENT:
                continue
            for step in scenario.steps:
                if not isinstance(step, sc.Spawn) or step.type in NEVER_DESPAWN:
                    continue
                with self.subTest(rule=rule, spawn=step.name):
                    tag = parse_snbt(step.nbt)
                    self.assertIn("PersistenceRequired", tag)
                    self.assertEqual(int(tag["PersistenceRequired"]), 1)

    def test_brain_reads_zombie_has_no_ai_and_a_roof(self):
        case = _Built.get()["bench.brain_read"][1][0]
        zombie = next(step for step in case.scenario.steps
                      if isinstance(step, sc.Spawn) and step.type == "minecraft:zombie")
        tag = parse_snbt(zombie.nbt)
        self.assertEqual(int(tag["NoAI"]), 1)
        self.assertEqual(int(tag["PersistenceRequired"]), 1)
        x, y, z = zombie.at
        roof = case.layout.get_block(x, y + 2, z).name
        self.assertNotIn(roof, ("minecraft:air", "minecraft:glass"))

    def test_spawns_zombie_is_under_a_roof(self):
        for rule in ("bench.spawn", "bench.spawn_twin"):
            case = _Built.get()[rule][1][0]
            spawn = next(s for s in case.scenario.steps if isinstance(s, sc.Spawn))
            x, y, z = spawn.at
            self.assertEqual(case.layout.get_block(x, y + 2, z).name,
                             "minecraft:stone_bricks")

    def test_brain_reads_twin_glazes_the_slot_and_nothing_else(self):
        rule = _Built.get()["bench.brain_read"][1][0].layout
        twin = _Built.get()["bench.brain_read_twin"][1][0].layout
        differ = [(x, y, z) for x in range(rule.size[0]) for y in range(rule.size[1])
                  for z in range(rule.size[2])
                  if rule.get_block(x, y, z) != twin.get_block(x, y, z)]
        self.assertEqual(differ, [(2, 2, 2)])
        self.assertEqual(twin.get_block(2, 2, 2).name, "minecraft:glass")


class PositionalTests(unittest.TestCase):
    def test_the_four_piston_cases_are_positional_and_no_other(self):
        for rule, (_, cases) in _Built.every().items():
            with self.subTest(rule=rule):
                self.assertIs(cases[0].positional, _name(rule) in POSITIONAL)


class IdTests(unittest.TestCase):
    def test_every_layout_state_is_one_the_game_has(self):
        for rule, (_, cases) in _Built.every().items():
            for state in cases[0].layout.histogram():
                with self.subTest(rule=rule, state=str(state)):
                    blockinfo.check_state(state)

    def test_every_entity_and_item_a_step_names_is_the_games(self):
        for rule, (_, cases) in _Built.every().items():
            for step in cases[0].scenario.steps:
                with self.subTest(rule=rule, step=repr(step)):
                    if isinstance(step, sc.Spawn):
                        for kind in step.riders():
                            iteminfo.check_entity(kind, data_version=DATA_VERSION)
                    what = getattr(step, "what", None)
                    if isinstance(what, str) and what.startswith("minecraft:"):
                        iteminfo.check_entity(what, data_version=DATA_VERSION)
                    if isinstance(step, sc.Still):
                        for kind in step.entities:
                            iteminfo.check_entity(kind, data_version=DATA_VERSION)
                    item = getattr(step, "item", None)
                    if isinstance(item, str):
                        iteminfo.check_item(item, data_version=DATA_VERSION)
                    until = getattr(step, "until", None)
                    if until is not None:
                        blockinfo.check_state((until[1], dict(until[2]) if len(until) > 2
                                               else {}))

    def test_every_layout_entity_is_the_games(self):
        for rule, (_, cases) in _Built.every().items():
            for tag in sc.layout_entities(cases[0].layout):
                with self.subTest(rule=rule):
                    iteminfo.check_entity(str(tag["id"]), data_version=DATA_VERSION)


def _steps(rule, kind=None):
    """The steps of ``bench.<rule>``'s scenario, those of ``kind`` alone
    where given."""
    steps = _Built.get()["bench." + rule][1][0].scenario.steps
    return [step for step in steps if kind is None or isinstance(step, kind)]


def _case(rule):
    return _Built.get()["bench." + rule][1][0]


def _differ(rule, twin):
    """The cells where two cases' layouts differ, the larger box's."""
    a, b = _case(rule).layout, _case(twin).layout
    size = tuple(max(p, q) for p, q in zip(a.size, b.size))

    def at(layout, cell):
        if all(c < n for c, n in zip(cell, layout.size)):
            return layout.get_block(*cell)
        return None
    return [(x, y, z) for x in range(size[0]) for y in range(size[1]) for z in range(size[2])
            if at(a, (x, y, z)) != at(b, (x, y, z))]


class PlayerTests(unittest.TestCase):
    """The player rows: ``player_near`` to ``raid``, with ``mob_alone``."""

    def test_player_near_hands_a_placed_spawner_its_zombie_by_an_egg(self):
        """A layout cannot hold a spawner's block entity, so the spawner is
        placed and the player uses a zombie spawn egg on it: the clicked
        cell is ``at`` moved one by the face (X10), the spawner's."""
        for rule in ("player_near", "player_near_twin"):
            with self.subTest(rule=rule):
                (place,) = _steps(rule, sc.Place)
                self.assertEqual(place.state, "minecraft:spawner")
                (use,) = _steps(rule, sc.UseItem)
                self.assertEqual(use.item, "minecraft:zombie_spawn_egg")
                clicked = tuple(c + d for c, d in zip(use.at, (0, 1, 0)))
                self.assertEqual(use.face, "up")
                self.assertEqual(clicked, place.at)
                (present,) = _steps(rule, sc.Present)
                self.assertEqual((present.what, present.at_least, present.within),
                                 ("minecraft:zombie", 1, 400))
                kinds = [type(step).__name__ for step in _steps(rule)]
                self.assertEqual(kinds, ["Stand", "Place", "UseItem", "Present"])

    def test_player_near_stands_8_off_and_its_twin_past_the_spawners_16(self):
        def off(rule):
            (stand,) = _steps(rule, sc.Stand)
            (place,) = _steps(rule, sc.Place)
            return sum((a - b) ** 2 for a, b in zip(stand.at, place.at)) ** 0.5
        self.assertEqual(off("player_near"), 8)
        self.assertGreater(off("player_near_twin"), 16)
        self.assertLessEqual(off("player_near_twin"), 32)

    def test_player_nears_cage_is_closed_and_roofed(self):
        layout = _case("player_near").layout
        self.assertEqual(layout.get_block(4, 5, 4).name, "minecraft:stone")
        for cell in ((0, 1, 4), (8, 1, 4), (4, 1, 0), (4, 1, 8)):
            self.assertEqual(layout.get_block(*cell).name, "minecraft:stone", cell)
        self.assertEqual(layout.get_block(4, 1, 4).name, "minecraft:air")

    def test_mob_alone_stands_next_after_player_near(self):
        bc = _load()
        names = [_name(rule) for rule, _, _ in bc.builds(DATA_VERSION, _bare)]
        self.assertEqual(names[names.index("player_near_twin") + 1], "mob_alone")

    def test_mob_alones_zombie_is_plain_roofed_and_alone(self):
        """No AI, not persistent, under a roof, no player: present at 200."""
        case = _case("mob_alone")
        (spawn,) = _steps("mob_alone", sc.Spawn)
        tag = parse_snbt(spawn.nbt)
        self.assertEqual(str(tag["id"]), "minecraft:zombie")
        self.assertEqual(int(tag["NoAI"]), 1)
        self.assertNotIn("PersistenceRequired", tag)
        x, y, z = spawn.at
        self.assertEqual(case.layout.get_block(x, y + 2, z).name, "minecraft:stone_bricks")
        self.assertEqual(case.scenario.players, 0)
        self.assertEqual(case.scenario.plan.reach, 0)
        waits = _steps("mob_alone", sc.Wait)
        self.assertEqual([wait.ticks for wait in waits], [200])
        (present,) = _steps("mob_alone", sc.Present)
        self.assertEqual((present.count, present.within), (1, 0))

    def test_mob_alones_twin_stands_a_player_140_off_and_the_zombie_goes(self):
        twin = _case("mob_alone_twin")
        (stand,) = _steps("mob_alone_twin", sc.Stand)
        (spawn,) = _steps("mob_alone_twin", sc.Spawn)
        self.assertEqual(spawn, _steps("mob_alone", sc.Spawn)[0])
        self.assertEqual(sum((a - b) ** 2 for a, b in zip(stand.at, spawn.at)) ** 0.5, 140)
        self.assertEqual(twin.scenario.plan.reach, 144)
        gone, at_200 = _steps("mob_alone_twin", sc.Present)
        self.assertEqual((gone.count, gone.within), (0, 5))
        self.assertEqual(at_200, _steps("mob_alone", sc.Present)[0])

    def test_player_hurts_twin_is_a_fall(self):
        (hurt,) = _steps("player_hurt", sc.Hurt)
        (fall,) = _steps("player_hurt_twin", sc.Hurt)
        self.assertEqual((hurt.by, hurt.amount), ("player", 100))
        self.assertEqual((fall.by, fall.amount), ("fall", 100))
        (orbs,) = _steps("player_hurt", sc.Present)
        self.assertEqual((orbs.what, orbs.at_least), ("minecraft:experience_orb", 1))

    def test_player_use_clicks_the_dirt_and_the_rail_its_twin_neither(self):
        rule, twin = _case("player_use").layout, _case("player_use_twin").layout
        sapling, cart = _steps("player_use", sc.UseItem)
        self.assertEqual((sapling.item, sapling.face), ("minecraft:oak_sapling", "up"))
        self.assertEqual((cart.item, cart.face), ("minecraft:minecart", "up"))
        self.assertEqual(rule.get_block(*sapling.at).name, "minecraft:dirt")
        self.assertEqual(rule.get_block(cart.at[0], 1, cart.at[2]).name, "minecraft:rail")
        self.assertEqual(twin.get_block(*sapling.at).name, "minecraft:stone")
        self.assertEqual(twin.get_block(cart.at[0], 1, cart.at[2]).name, "minecraft:air")
        self.assertEqual(_steps("player_use"), _steps("player_use_twin"))

    def test_player_bucket_reads_a_source_in_a_walled_cup(self):
        (use,) = _steps("player_bucket", sc.UseItem)
        (twin_use,) = _steps("player_bucket_twin", sc.UseItem)
        self.assertEqual((use.item, use.face), ("minecraft:water_bucket", None))
        self.assertEqual(twin_use.item, "minecraft:bucket")
        (read,) = _steps("player_bucket", sc.Read)
        cup = (use.at[0], use.at[1] + 1, use.at[2])
        self.assertEqual((read.read, read.at, read.expect),
                         ("fluid", cup, {"fluid.source": True}))
        layout = _case("player_bucket").layout
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            self.assertEqual(layout.get_block(cup[0] + dx, cup[1], cup[2] + dz).name,
                             "minecraft:stone")

    def test_player_ride_sends_a_ridden_and_an_empty_cart(self):
        (ride,) = _steps("player_ride", sc.Ride)
        ridden, empty = _steps("player_ride", sc.Present)
        self.assertEqual(ride.key, ridden.where["key"])
        self.assertNotEqual(ridden.where["key"], empty.where["key"])
        self.assertTrue(ridden.where["resting"] and empty.where["resting"])
        self.assertGreater(ridden.low[0], empty.high[0])
        self.assertEqual(len(_steps("player_ride", sc.Press)), 2)
        self.assertEqual(len(sc.layout_entities(_case("player_ride").layout)), 2)

    def test_player_effect_reads_the_effect_twice_and_its_twin_gives_none(self):
        (effect,) = _steps("player_effect", sc.Effect)
        self.assertEqual(_steps("player_effect_twin", sc.Effect), [])
        given, later = _steps("player_effect", sc.Read)
        self.assertEqual((given.read, later.read), ("player", "player"))
        want = {f"player.effects.{effect.id}.amplifier": effect.amplifier,
                f"player.effects.{effect.id}.duration": effect.ticks}
        self.assertEqual(given.expect, want)
        self.assertEqual(later.expect, want)
        self.assertEqual([wait.ticks for wait in _steps("player_effect", sc.Wait)], [100])
        self.assertEqual(_steps("player_effect", sc.Read),
                         _steps("player_effect_twin", sc.Read))

    def test_player_bucket_and_player_effect_derive_entities_by_the_player(self):
        """Neither states an entity step beside its Stand and UseItem."""
        for rule in ("player_bucket", "player_effect"):
            with self.subTest(rule=rule):
                self.assertTrue(_case(rule).scenario.entities)
                self.assertFalse(_case(rule).scenario.plan)

    def test_raid_after_the_omen_judged_by_raiders_within_800(self):
        steps = _steps("raid")
        kinds = [type(step).__name__ for step in steps]
        self.assertLess(kinds.index("Effect"), kinds.index("Raid"))
        (effect,) = _steps("raid", sc.Effect)
        self.assertEqual(effect.id, "minecraft:raid_omen")
        (read,) = _steps("raid", sc.Read)
        self.assertEqual((read.read, read.expect), ("raid", {"raid.active": True}))
        (twin_read,) = _steps("raid_twin", sc.Read)
        self.assertEqual((twin_read.read, twin_read.expect), ("raid", None))
        raiders = _steps("raid", sc.Present)[-1]
        self.assertEqual((raiders.what, raiders.at_least, raiders.within),
                         ("#minecraft:raiders", 1, 800))
        self.assertEqual(len(_steps("raid", sc.Spawn)), 3)
        self.assertEqual(_steps("raid_twin", sc.Spawn), [])
        self.assertEqual(_steps("raid_twin", sc.Present)[-1], raiders)
        beds = [state for state in _case("raid").layout.histogram()
                if state.name == "minecraft:red_bed"]
        self.assertEqual(len(beds), 2)

    def test_a_raids_wave_is_put_inside_the_box_its_raiders_are_counted_in(self):
        """P-spike: at a reach of 96 a raid's wave could be put in the
        copy's forced chunks past its claim, where nothing read it; the
        reach now holds every spawn ``Raid.findRandomSpawnPos`` can choose
        round any cell of the hamlet's floor, ``RAID_ROOM`` inside the box
        the raiders are counted in, and 110 is the least that does."""
        b = _load()
        self.assertEqual(b.raid_spawn_offsets(), (-98, 103))
        self.assertEqual(b.raid_spawn_offsets(19), (-10, 7))
        low, high = b.raid_spawn_offsets()
        floor = [(x, z) for x in range(1, 8) for z in range(1, 6)]

        def holds(reach, room):
            (x0, _, z0), (x1, _, z1) = b._reach_box(b.RAID_SIZE, reach)
            return all(x0 + room <= x + low and x + high <= x1 - room
                       and z0 + room <= z + low and z + high <= z1 - room
                       for x, z in floor)

        self.assertTrue(holds(b.RAID_REACH, b.RAID_ROOM))
        self.assertFalse(holds(b.RAID_REACH - 1, b.RAID_ROOM))
        self.assertFalse(holds(96, 0))
        for rule in ("raid", "raid_twin"):
            with self.subTest(rule=rule):
                scenario = _case(rule).scenario
                self.assertEqual(scenario.plan.reach, b.RAID_REACH)
                counted = _steps(rule, sc.Present)[-1]
                self.assertEqual((counted.low, counted.high),
                                 b._reach_box(b.RAID_SIZE, b.RAID_REACH))


class WorldTests(unittest.TestCase):
    """The world rows: ``place`` to ``nether_copy``."""

    def test_place_lights_the_lamp_and_its_twin_places_stone(self):
        (place,) = _steps("place", sc.Place)
        (stone,) = _steps("place_twin", sc.Place)
        self.assertEqual((place.block, stone.block),
                         ("minecraft:redstone_block", "minecraft:stone"))
        self.assertEqual(_case("place").layout.get_block(1, 1, 1).name,
                         "minecraft:redstone_lamp")

    def test_place_fluid_runs_in_bench_level_7_seven_past_the_head(self):
        source, gone = _steps("place_fluid", sc.Place)
        self.assertEqual(_case("place_fluid").scenario.plan.environment, "bench")
        self.assertEqual((source.block, gone.block), ("minecraft:water", "minecraft:air"))
        seventh = _steps("place_fluid", sc.Expect)[0]
        self.assertEqual(seventh.at[0] - source.at[0], 7)
        self.assertEqual(seventh.props, {"level": "7"})
        (read,) = _steps("place_fluid", sc.Read)
        self.assertEqual((read.read, read.at), ("fluid", seventh.at))
        self.assertEqual(len(_steps("place_fluid", sc.Still)), 2)
        layout = _case("place_fluid").layout
        twin_source = _steps("place_fluid_twin", sc.Place)[0]
        between = (twin_source.at[0] + 1, 1, 1)
        self.assertEqual(layout.get_block(*between).name, "minecraft:stone")
        self.assertLess(twin_source.at[0], source.at[0])

    def test_env_no_conversion_places_a_source_at_each_end_of_three(self):
        a, b = _steps("env_no_conversion", sc.Place)
        self.assertEqual(b.at[0] - a.at[0], 2)
        (read,) = _steps("env_no_conversion", sc.Read)
        self.assertEqual(read.at, (a.at[0] + 1, a.at[1], a.at[2]))
        self.assertEqual(read.expect, {"fluid.source": False})
        layout = _case("env_no_conversion").layout
        for x in range(a.at[0], b.at[0] + 1):
            self.assertEqual(layout.get_block(x, 0, a.at[2]).name, "minecraft:stone")
        self.assertEqual(_steps("env_no_conversion"), _steps("env_no_conversion_twin"))

    def test_biome_reads_plains_and_its_twin_fills_nothing(self):
        (fill,) = _steps("biome", sc.Biome)
        self.assertEqual((fill.biome, fill.low), ("minecraft:plains", None))
        self.assertEqual(_steps("biome_twin", sc.Biome), [])
        self.assertEqual(_steps("biome", sc.Read), _steps("biome_twin", sc.Read))

    def test_biome_box_fills_past_32768_twice_its_twin_another_biome(self):
        first, second = _steps("biome_box", sc.Biome)
        volume = 1
        for low, high in zip(first.low, first.high):
            volume *= high - low + 1
        self.assertGreater(volume, 32768)
        self.assertEqual(first, second)
        twin_first, twin_second = _steps("biome_box_twin", sc.Biome)
        self.assertEqual(twin_first, first)
        self.assertNotEqual(twin_second.biome, first.biome)
        reads = _steps("biome_box", sc.Read)
        self.assertEqual({read.at for read in reads}, {first.low, first.high})

    def test_nether_copy_is_a_lamp_line_on_netherrack_with_no_dust(self):
        for rule in ("nether_copy", "nether_copy_twin"):
            with self.subTest(rule=rule):
                case = _case(rule)
                names = {state.name for state in case.layout.histogram()}
                self.assertIn("minecraft:netherrack", names)
                self.assertNotIn("minecraft:stone", names)
                self.assertNotIn("minecraft:redstone_wire", names)
                self.assertFalse(case.positional)
        self.assertEqual(_differ("nether_copy", "nether_copy_twin"), [(1, 1, 1)])


class EnvironmentTests(unittest.TestCase):
    """The environment and clock rows: ``env_night_spawn`` to
    ``format4_entities``."""

    def test_every_turning_scenario_opens_with_set_time_12000(self):
        for rule, (_, cases) in _Built.every().items():
            scenario = cases[0].scenario
            with self.subTest(rule=rule):
                self.assertIs(scenario.clock, _name(rule) in TURNING)
                if _name(rule) in TURNING or _name(rule) == "env_turning_twin":
                    self.assertIsInstance(scenario.steps[0], sc.SetTime)
                    self.assertEqual(scenario.steps[0].time, 12000)

    def test_env_night_spawn_fills_the_surface_and_leaves_the_room(self):
        (fill,) = _steps("env_night_spawn", sc.Biome)
        self.assertEqual(fill.biome, "minecraft:mushroom_fields")
        (present,) = _steps("env_night_spawn", sc.Present)
        self.assertEqual((present.what, present.at_least, present.within),
                         ("category:monster", 1, 12000))
        self.assertLess(fill.high[1], present.low[1])
        (stand,) = _steps("env_night_spawn", sc.Stand)
        self.assertGreaterEqual(present.low[1] - stand.at[1], 24)
        self.assertEqual(_steps("env_night_spawn"), _steps("env_night_spawn_twin"))

    def test_clock_wait_is_not_met_at_tick_0_and_ends_6000_on(self):
        at_start, dusk = _steps("clock_wait", sc.AwaitClock)
        self.assertEqual((at_start.at_least, at_start.within), (18000, 0))
        self.assertEqual(dusk.at_least - 12000, 6000)
        self.assertGreaterEqual(dusk.within, 6000)
        layout = _case("clock_wait").layout
        self.assertEqual(layout.get_block(1, 1, 1),
                         BlockState.parse("minecraft:daylight_detector[inverted=true,"
                                          "power=0]"))
        self.assertEqual(_steps("clock_wait"), _steps("clock_wait_twin"))

    def test_long_step_waits_100000(self):
        self.assertEqual([wait.ticks for wait in _steps("long_step", sc.Wait)], [100000])

    def test_long_steps_twin_240001_is_refused_both_sides(self):
        """Python's bound refuses 240,001 as made and as read; the driver's
        bound, by its text, is the same 240,000."""
        sc.Wait(240000)
        with self.assertRaises(NBTError):
            sc.Wait(240001)
        self.assertEqual(sc._step_from_json(["wait", {"ticks": 240000}]).ticks, 240000)
        with self.assertRaises(NBTError):
            sc._step_from_json(["wait", {"ticks": 240001}])
        with open(os.path.join(_TOOLS, "gametest", "Bench.java"), encoding="utf-8") as handle:
            self.assertIn("static final int MAX_TICKS = 240000;", handle.read())

    def test_structure_counts_a_wither_skeleton_in_the_nether(self):
        steps = _steps("structure")
        (start,) = _steps("structure", sc.Structure)
        self.assertEqual(start.id, "minecraft:fortress")
        (read,) = _steps("structure", sc.Read)
        self.assertEqual((read.read, read.mobs), ("mobs", "monster"))
        self.assertEqual(read.expect, {"fortress_bounds": True})
        (twin_read,) = _steps("structure_twin", sc.Read)
        self.assertEqual((twin_read.mobs, twin_read.expect), ("monster", None))
        present = _steps("structure", sc.Present)[-1]
        self.assertEqual((present.what, present.at_least),
                         ("minecraft:wither_skeleton", 1))
        self.assertLess(steps.index(start), steps.index(read))
        self.assertEqual(_steps("structure_twin", sc.Structure), [])
        self.assertEqual(_case("structure").layout.get_block(4, 0, 4).name,
                         "minecraft:nether_bricks")

    def test_format4_entities_is_format_4_with_no_plan(self):
        case = _case("format4_entities")
        scenario = case.scenario
        self.assertEqual(scenario.plan, sc.Plan())
        self.assertFalse(scenario.plan)
        self.assertIs(scenario.entities, False)
        self.assertIsNone(scenario.plan_record())
        kinds = [type(step).__name__ for step in scenario.steps]
        self.assertEqual(kinds[:3], ["Snapshot", "Wake", "Unchanged"])
        self.assertEqual(kinds[-1], "Unchanged")
        format4 = {sc.Use, sc.Press, sc.Drop, sc.Pulse, sc.SetTime, sc.Wait, sc.Wake,
                   sc.Snapshot, sc.Unchanged, sc.Expect, sc.WaitUntil, sc.Delay,
                   sc.Sample, sc.Put, sc.Holds, sc.Lying, sc.Still, sc.Grow}
        for step in scenario.steps:
            self.assertIn(type(step), format4)
        (shot,) = _steps("format4_entities", sc.Holds)
        self.assertEqual(shot.item, "minecraft:firework_rocket")
        self.assertEqual(sc.layout_entities(case.layout), [])
        self.assertEqual(case.layout.get_block(1, 1, 1).properties["facing"], "up")


class DiscardReachTwinTests(unittest.TestCase):
    """``discard_reach``'s twin is no game case: a discard whose box lies
    past the plan's reach is refused here, past either corner."""

    def _scenario(self, low, high):
        bc = _load()
        return sc.Scenario("reach", (sc.Discard("minecraft:minecart", low, high),),
                           sc.Plan(reach=bc.REACH))

    def test_a_box_within_the_reach_passes(self):
        bc = _load()
        sc._inside_steps(self._scenario(bc.REACH_LOW, bc.REACH_HIGH), bc.REACH_SIZE,
                         "reach")

    def test_a_box_past_the_reach_is_refused_on_either_side(self):
        bc = _load()
        width, height, length = bc.REACH_SIZE
        past_high = (width + bc.REACH + 1, 2, 2)
        past_low = (-1 - bc.REACH - 1, 0, 0)
        for low, high in ((bc.REACH_LOW, past_high), (past_low, bc.REACH_HIGH)):
            with self.subTest(low=low, high=high):
                with self.assertRaises(NBTError):
                    sc._inside_steps(self._scenario(low, high), bc.REACH_SIZE, "reach")

    def test_the_compile_refuses_it_too(self):
        pm = importlib.import_module("probe_machines")
        bc = _load()
        scenario = self._scenario(bc.REACH_LOW, (bc.REACH_SIZE[0] + bc.REACH + 1, 2, 2))
        with self.assertRaises(NBTError):
            pm.compile_layout_cases("bench.discard_reach_twin", "bench",
                                    bc._reach_layout(DATA_VERSION), (scenario,),
                                    expect="fail", frames=bc.SOUTH)


if __name__ == "__main__":
    unittest.main()
