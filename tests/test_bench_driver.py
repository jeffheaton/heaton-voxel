"""The H1 driver's text, held statement by statement.

``tools/gametest/Bench.java`` is the game half of the harness, and nothing
in the suite starts the game, so what H1 changed in it is held here by its
text, the way ``tests/test_probe_machines.py``'s ``ProtocolTests`` holds the
rest: every statement H1 added runs under a plan field (``entities``,
``reach``, ``explosive``, ``clock``), under the ``case`` of an op no
committed case names, or under a ``has()`` test of a field no committed step
carries, so an input that names none runs as it did before H1 (rule 2). The
four places the spike's scratch driver broke that are each pinned under the
field H1 put them under; the three hooks ``finish()`` calls are pinned by
their first statements; every tick bound is the one ``MAX_TICKS``; the op
switches name ``game_harness.STEP_OPS`` and protocol 1's three new ``_abs``
forms share each op's one implementation; the end sweep takes every key it
bound; and the spike's ``poi`` and ``spawning`` reads are gone. The methods
every committed case runs and S2 changes are each held as a normal form, the
statements an input naming no plan field and no new field runs, so a guard
S2 drops there fails here and not first in the pilot's A/B run.

None of it starts the game: what the driver does is asked of the game by
the pilot's development runs, never by the suite.
"""

from __future__ import annotations

import importlib
import os
import re
import sys
import unittest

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


gh = _load("game_harness")

from heaton_voxel.craft.build.machines import scenario  # noqa: E402


def _text() -> str:
    with open(gh.BENCH_JAVA, encoding="utf-8") as handle:
        return handle.read()


def _blocks(text: str, signature: str) -> list:
    """Every block of ``text`` opened by a line holding ``signature`` and
    ending in ``{``, in file order, each from the signature to its closing
    brace, by counting braces outside string and character literals and
    ``//`` comments."""
    found = []
    start = 0
    while True:
        at = text.find(signature, start)
        if at < 0:
            return found
        start = at + 1
        line_end = text.find("\n", at)
        if not text[at:line_end].rstrip().endswith("{"):
            continue
        depth, i = 0, text.index("{", at)
        while True:
            if text.startswith("//", i):
                i = text.index("\n", i)
                continue
            char = text[i]
            if char in "\"'":
                end = i + 1
                while text[end] != char:
                    end += 2 if text[end] == "\\" else 1
                i = end + 1
                continue
            if char == "{":
                depth += 1
            elif char == "}":
                depth -= 1
                if depth == 0:
                    found.append(text[at:i + 1])
                    break
            i += 1


def _one(text: str, signature: str) -> str:
    blocks = _blocks(text, signature)
    if len(blocks) != 1:
        raise AssertionError(f"{signature!r} opens {len(blocks)} blocks in Bench.java, not one")
    return blocks[0]


def _code(text: str) -> str:
    """Java text with its ``//`` comments taken out, line by line."""
    return "\n".join(line.split("//", 1)[0] for line in text.splitlines())


def _statements(block: str) -> list:
    """The body of a block as its lines of code, comments and blank lines
    out, stripped: the first is the block's first statement."""
    body = _code(block[block.index("{") + 1:block.rindex("}")])
    return [line.strip() for line in body.splitlines() if line.strip()]


def _class(text: str, name: str) -> str:
    return _one(text, f"class {name} ")


TEXT = _text()
CODE = _code(TEXT)
EXECUTION = _class(TEXT, "Execution")
COPIES = _class(TEXT, "Copies")
RUN = _class(TEXT, "Run")


class HookTests(unittest.TestCase):
    def test_execution_declares_the_three_hooks_empty(self):
        """``LevelStage.Asks`` extends ``Execution`` and calls its
        ``finish()``, as do the calibration and the sweeps: each hook is an
        empty method there, so they run nothing new."""
        for hook in ("void sweep() {", "void stampClock() {", "void handOn() {"):
            with self.subTest(hook=hook):
                self.assertEqual(_statements(_one(EXECUTION, hook)), [])

    def test_finish_calls_the_hooks_and_hands_on_in_a_finally(self):
        """``finish()`` sweeps and stamps before ``complete()``, in a try of
        their own, and hands the turn on in a ``finally`` round the rest, so
        an execution that faulted before placement still hands it on."""
        finish = _code(_one(EXECUTION, "void finish() {"))
        self.assertLess(finish.index("sweep();"), finish.index("stampClock();"))
        self.assertLess(finish.index("stampClock();"), finish.index("complete();"))
        self.assertLess(finish.index("complete();"), finish.index("release();"))
        tail = finish[finish.index("} finally {"):]
        self.assertIn("handOn();", tail)
        self.assertNotIn("handOn();", finish[:finish.index("} finally {")])
        self.assertLess(finish.index("release();"), finish.index("} finally {"))

    def test_each_copies_override_begins_with_its_guard(self):
        """In ``Copies`` each hook's first statement is the plan field it
        runs under: the sweep under ``entities`` (and ``explosive``, which
        needs it), before any touch of the static ``EXPLOSIVE`` map; the
        clock's stamp and its turn under ``clock``."""
        guards = {"void sweep() {": "if (!planEntities && !explosive) {",
                  "void stampClock() {": "if (!planClock) {",
                  "void handOn() {": "if (!planClock) {"}
        for hook, guard in guards.items():
            with self.subTest(hook=hook):
                body = _statements(_one(COPIES, hook))
                self.assertEqual(body[:3], [guard, "return;", "}"])
        sweep = _code(_one(COPIES, "void sweep() {"))
        self.assertLess(sweep.index("if (!planEntities && !explosive) {"), sweep.index("EXPLOSIVE"))
        for hook in guards:
            with self.subTest(override=hook):
                at = COPIES.index(hook)
                self.assertIn("@Override", COPIES[COPIES.rfind("\n\n", 0, at):at])


class RuleTwoTests(unittest.TestCase):
    """The four places the spike's driver reached an unplanned input, each
    under its field, and the rest of what H1 added that runs at read or
    placement."""

    def test_no_player_is_ticked(self):
        """The spike called ``tickPlayers()`` from every call and took a
        player's ``"tick": true``; both are cut, with what counted the
        ticks, and a ``tick`` is refused by name."""
        for gone in ("tickPlayers", "tickPlayer", "playerTicks", "doTick", '"ticked"'):
            with self.subTest(gone=gone):
                self.assertNotIn(gone, CODE)
        check = _code(_one(COPIES, "void check(JsonObject step) {"))
        player = check[check.index('case "player" -> {'):check.index('case "hurt" -> {')]
        self.assertIn('if (step.has("tick")) {\n', player)
        self.assertIn("throw new IllegalArgumentException(\"player: tick is not taken", player)

    def test_the_template_is_asked_what_explodes_only_when_planned(self):
        read = _code(_one(COPIES, "JsonArray read() {"))
        guarded = read[read.index("if (planEntities || explosive) {"):]
        self.assertIn("checkTemplate(template);", guarded[:guarded.index("Vec3i actual")])
        self.assertEqual(read.count("checkTemplate("), 1)

    def test_the_placed_charge_scan_runs_only_when_explosive(self):
        place = _code(_one(COPIES, "void place() {"))
        scan = place.index("PrimedTnt.class")
        self.assertEqual(place.count("PrimedTnt"), 2)
        self.assertEqual(place[place.rindex("if (", 0, scan):scan].split("\n")[0].strip(),
                         "if (explosive) {")
        registry = place.index("EXPLOSIVE.computeIfAbsent")
        self.assertEqual(place[place.rindex("if (", 0, registry):registry].split("\n")[0].strip(),
                         "if (explosive) {")
        bind = place.index("copy.bindPlaced();")
        self.assertEqual(place[place.rindex("if (", 0, bind):bind].split("\n")[0].strip(),
                         "if (planEntities) {")

    def test_explosive_is_refused_without_entities_as_the_plan_is_read(self):
        plan = _code(_one(COPIES, "void readPlan(JsonObject json) {"))
        self.assertIn("if (explodes && !entities) {", plan)
        self.assertIn("throw new IllegalArgumentException(\"explosive is true and entities is not", plan)
        read = _code(_one(COPIES, "JsonArray read() {"))
        self.assertLess(read.index("readPlan(json);"), read.index("copies.add(new Copy("))

    def test_the_reach_adds_chunks_only_past_zero_after_the_pristine_loop(self):
        """At reach 0 the forced-chunk list is the pristine loop's, in the
        pristine order: the copies' chunks, then each player's; the reach's
        are added after it, under ``reach > 0``."""
        begin = _code(_one(COPIES, "void begin() {"))
        players = begin.index("for (JsonElement stand : stands) {")
        guard = begin.index("if (reach > 0) {")
        self.assertLess(begin.index("needed.addAll(under);"), players)
        self.assertLess(players, guard)
        self.assertLess(guard, begin.index("needed.addAll(copy.reachChunks);"))
        self.assertLess(begin.index("needed.addAll(copy.reachChunks);"), begin.index("boxChunks.addAll(under);"))
        self.assertEqual(begin.count("reachChunks"), 1)
        copy = _code(_one(COPIES, "Copy(String label, int[] at, int[] reference) {"))
        self.assertIn("if (reach > 0) {", copy)
        self.assertLess(copy.index("if (reach > 0) {"), copy.index("reachChunks.add("))
        self.assertIn("this.reachBox = box;", copy)

    def test_keys_are_written_only_under_entities(self):
        json = _code(_one(COPIES, "JsonObject json() {"))
        guarded = json[json.index("if (planEntities) {"):]
        for written in ('json.add("keys", bound);', 'json.add("swept", swept);',
                        'json.add("escaped", escaped);'):
            with self.subTest(written=written):
                self.assertIn(written, guarded)
                self.assertEqual(json.count(written), 1)
        self.assertNotIn("!keys.isEmpty()", json)

    def test_the_clock_rule_reads_its_step_index_only_under_clock(self):
        read = _code(_one(COPIES, "JsonArray read() {"))
        self.assertIn("if (planClock) {\n                        checking = i;", read)
        self.assertEqual(CODE.count("checking = "), 1)


class UnplannedPathTests(unittest.TestCase):
    """The statements H1 added inside methods every committed case runs --
    the call, the step switch, the waits and the item counts -- each pinned
    under the field or ``has()`` it runs under, so an input that names none
    takes the pristine path."""

    def test_the_call_adds_only_the_guarded_fuse_scans_and_the_stamp(self):
        """``call()`` is the pristine call with these additions: S2's turn
        (D15) as the unplaced branch's first statement, under ``clock``, with
        the await's seconds counted from the turn and the whole wait kept
        beside them under ``clock`` alone, and tick 0's events stamped in
        tick 0 under ``clock``, so a step-0 ``time`` reads the clock it set;
        each fuse scan directly under
        ``if (explosive) {``; S2's escape guard (D8) under ``entities``,
        after the level's tick is guarded and before any step reads; and
        ``stampClock()``, which returns at once without ``clock``."""
        self.assertEqual(_statements(_one(COPIES, "void call(long tick) {")), [
            "if (!placed) {",
            "if (planClock && !myTurn(tick)) {", "return;", "}",
            "waiting.removeIf(chunk -> ready(level, chunk));",
            "double seconds = planClock ? turnSeconds() : seconds();",
            'awaited.addProperty("ticks", tick);',
            'awaited.addProperty("seconds", seconds);',
            "if (planClock) {", 'awaited.addProperty("start_seconds", seconds());', "}",
            "if (waiting.isEmpty()) {",
            "place();",
            "placed = true;",
            "placedTime = level.getGameTime();",
            "advance(0);",
            "if (explosive) {", "fuseGuard(true);", "}",
            "if (planClock) {", "stampClock();", "}",
            "} else if (seconds > awaitSeconds) {",
            "long first = waiting.get(0);",
            'awaited.addProperty("waiting", waiting.size());',
            'fault("await: " + waiting.size() + " of " + chunks.size() + " chunks not ready after "',
            '+ seconds + " s, the first (" + ChunkPos.getX(first) + ", " + ChunkPos.getZ(first) + ")");',
            "finish();",
            "}",
            "return;",
            "}",
            "long now = level.getGameTime() - placedTime;",
            "guard(now);",
            "if (explosive) {", "fuseGuard(false);", "}",
            "if (planEntities) {", "escapes(now);", "}",
            "endPulses(now);",
            "Growth.due(level, growths, now);",
            "sampleDue(now);",
            "advance(now);",
            "if (explosive) {", "fuseGuard(true);", "}",
            "stampClock();",
        ])

    def test_the_stamp_reads_the_overworld_clock_and_the_game_time(self):
        body = _statements(_one(COPIES, "void stampClock() {"))
        self.assertIn('detail.addProperty("clock", level.getOverworldClockTime());', body)
        self.assertIn('detail.addProperty("game_time", level.getGameTime());', body)
        self.assertIn("copy.stamped = copy.events.size();", body)

    def test_the_step_switch_takes_h1_s_arms_only_under_their_fields(self):
        perform = _code(_one(COPIES, "Hold perform(JsonObject step, long now) {"))
        arms = {
            'case "snapshot" -> {': [
                'String name = step.get("name").getAsString();',
                "for (Copy copy : copies) {",
                "JsonObject snapshot = copy.snapshot(now);",
                'if (step.has("entities")) {',
                'snapshot.add("entities", entityList(copy, step.get("entities"), name));',
                "}",
                "copy.snapshots.add(name, snapshot);",
                "}"],
            'case "record" -> {': [
                "if (extraRecord(step)) {", "recordExtra(step, now);",
                "} else {", "record(step, now);", "}"],
            'case "sample" -> {': [
                'if (step.has("entity")) {', "entitySample(step, now);",
                "} else {", "sample(step, now);", "}"],
        }
        for arm, expected in arms.items():
            with self.subTest(arm=arm):
                self.assertEqual(_statements(_one(perform, arm)), expected)
        self.assertEqual(_statements(_one(COPIES, "static boolean extraRecord(JsonObject step) {")), [
            "for (String read : EXTRA_READS) {", "if (step.has(read)) {", "return true;", "}", "}",
            "return false;"])

    def test_a_window_counts_from_the_step_only_where_asked(self):
        """An ``entities`` or ``clock`` condition, or a step naming
        ``window``, counts its window from the step and says so in its event;
        any other counts from the last stimulus, its event as before."""
        self.assertEqual(_statements(_one(COPIES, "static boolean windowFromStep(JsonObject step, "
                                                  "boolean special) {")), [
            'if (step.has("window")) {', 'return step.get("window").getAsString().equals("step");', "}",
            "return special;"])
        self.assertEqual(_statements(_one(COPIES, "static void windowDetail(JsonObject event, JsonObject step, "
                                                  "boolean fromStep, long origin, int timeout) {"))[:3], [
            'if (!fromStep && !step.has("window")) {', "return;", "}"])
        self.assertEqual(_statements(_one(COPIES, "static boolean special(JsonObject condition) {")), [
            'return condition.has("entities") || condition.has("clock");'])
        wait = _statements(_one(COPIES, "Hold waitUntil(JsonObject step, long now) {"))
        self.assertIn('boolean special = step.has("entities") || step.has("clock");', wait)
        self.assertIn("boolean fromStep = windowFromStep(step, special);", wait)
        watch = _statements(_one(COPIES, "Hold watch(JsonObject step, long now) {"))
        self.assertIn("boolean fromStep = windowFromStep(step, special(first) || special(then));", watch)
        for name, body in (("waitUntil", wait), ("watch", watch)):
            with self.subTest(method=name):
                self.assertEqual(body.count("origin[i] = fromStep ? now : since[i];"), 1)
                self.assertFalse([line for line in body if line.startswith("origin[i] =")
                                  and line != "origin[i] = fromStep ? now : since[i];"])
                self.assertIn("if (held || tick >= origin[i] + timeout) {" if name == "waitUntil"
                              else "origin[i] = fromStep ? now : since[i];", body)

    def test_an_item_count_takes_a_range_only_where_it_names_no_count(self):
        matches = _statements(_one(TEXT, "static boolean matches(Map<String, Integer> totals, "
                                         "JsonObject asked) {"))
        self.assertEqual(matches[-5:], [
            'if (!asked.has("count")) {',
            'return (!asked.has("at_least") || total >= asked.get("at_least").getAsInt())',
            '&& (!asked.has("at_most") || total <= asked.get("at_most").getAsInt());',
            "}",
            'return total == asked.get("count").getAsInt();'])
        asked = _statements(_one(TEXT, "static void asked(JsonElement element, String what) {"))
        self.assertIn('if (!asked.has("count") && (asked.has("at_least") || asked.has("at_most"))) {', asked)
        self.assertEqual(asked[-1], 'integer(asked.get("count"), what + " count", 0, 100000);')

    def test_the_time_rule_and_a_clock_condition_need_clock(self):
        check = _statements(_one(COPIES, "void check(JsonObject step) {"))
        self.assertIn("if (planClock && checking != 0) {", check)
        condition = _code(_one(COPIES, "void condition(JsonObject condition, boolean stateOnly) {"))
        guard = condition.index("if (!planClock) {")
        self.assertIn('throw new IllegalArgumentException("a clock condition: only under \\"clock\\": true");',
                      condition[guard:])
        self.assertLess(guard, condition.index("clockCondition("))
        self.assertEqual(condition.count("clockCondition("), 1)


class ClockReadTests(unittest.TestCase):
    """Every clock the driver reads is the overworld's, the one each test
    environment sets (``TestEnvironmentDefinition$ClockTime.setup``, through
    the server's ``clockManager``), whatever the case's dimension.
    ``Level.getDefaultClockTime`` reads the level's own dimension type's
    clock, which the nether has none of, so it answers 0 there
    (``Optional.orElse(0)``, javap 26.4): the pilot's ``P-bench`` found
    every nether case's environment recorded at clock 0 and refused by gate
    1, which holds the record to the overworld's pin."""

    def test_no_clock_is_read_off_the_levels_own_dimension(self):
        self.assertNotIn("getDefaultClockTime", CODE)

    def test_the_environment_the_condition_and_its_record_read_the_overworld_clock(self):
        environment = _statements(_one(TEXT, "JsonObject environment() {"))
        self.assertIn('json.addProperty("clock", level.getOverworldClockTime());', environment)
        holds = _code(_one(COPIES, "boolean specialHolds(Copy copy, JsonObject condition) {"))
        self.assertIn("return level.getOverworldClockTime() >= ", holds)
        observe = _code(_one(COPIES, "void specialObserve(Copy copy, JsonObject condition, "
                                     "JsonObject event) {"))
        self.assertIn('event.addProperty("clock", level.getOverworldClockTime());', observe)
        self.assertEqual(CODE.count("getOverworldClockTime()"), 4)


class BiomeEventTests(unittest.TestCase):
    """A biome fill's event carries ``set`` and nothing that moves by site:
    ``set`` is counted per block (``FillBiomeCommand``, javap 26.4), the same
    at every site, while the count of chunk-column pieces the fill was split
    into moves with where the copy's box falls against chunk borders.
    Recorded beside ``set``, ``normalize`` kept it, and ``bench.biome`` came
    out "varies" wherever its copies stood at more than one site (the
    pilot's ``P-bench``); under the event's ``detail`` it was gate 9's rule
    2 fault, since a case naming no plan field carries no detail. So it is
    not written."""

    def test_the_event_writes_set_and_no_piece_count(self):
        fill = _statements(_one(COPIES, "void fillBiome(JsonObject step, long now) {"))
        self.assertIn('event.addProperty("set", set);', fill)
        self.assertFalse([line for line in fill if "pieces" in line], fill)
        self.assertFalse([line for line in fill if '"detail"' in line], fill)


class ExplosiveIdTests(unittest.TestCase):
    """``EXPLOSIVE_TYPES`` holds whole ids, so a bare one (``creeper``), which
    the registry takes, must not reach it unparsed."""

    def test_a_spawn_takes_only_a_whole_id(self):
        check = _statements(_one(COPIES, "void checkSpawn(JsonObject step) {"))
        whole = check.index("if (id == null || !id.toString().equals(type)) {")
        self.assertEqual(check[whole + 1],
                         'throw new IllegalArgumentException("spawn: type " + type + ": not a whole id");')
        self.assertLess(whole, check.index("explosiveEntities(tag, explosives, \"spawn \" + name);"))
        perform = _code(_one(RUN, "void perform(long tick, JsonObject step) {"))
        spawn_abs = perform[perform.index('case "spawn_abs" -> {'):perform.index('case "discard_abs" -> {')]
        whole = spawn_abs.index("if (id == null || !id.toString().equals(type)) {")
        self.assertIn('"spawn_abs: type " + type + ": not a whole id"', spawn_abs[whole:])
        self.assertLess(whole, spawn_abs.index('type.equals("minecraft:player")'))

    def test_what_explodes_is_read_by_its_parsed_id(self):
        """A passenger or a template entity is stored by whatever id its
        writer gave, and the game parses it whole."""
        body = _statements(_one(COPIES, "static void explosiveEntities(CompoundTag tag, List<String> found, "
                                        "String what) {"))
        self.assertEqual(body[:3], [
            'Identifier parsed = Identifier.tryParse(tag.getStringOr("id", ""));',
            'String id = parsed == null ? "" : parsed.toString();',
            "if (EXPLOSIVE_TYPES.contains(id)) {"])

    def test_a_refused_plan_sets_no_field(self):
        """``readPlan`` throws before it assigns, so the hooks ``finish()``
        runs for a refused input find every field false and sweep nothing."""
        plan = _statements(_one(COPIES, "void readPlan(JsonObject json) {"))
        throw = plan.index("if (explodes && !entities) {")
        for field in ("planEntities = entities;", "reach = planReach;", "explosive = explodes;",
                      "planClock = clock;"):
            with self.subTest(field=field):
                self.assertGreater(plan.index(field), throw)
        self.assertFalse([line for line in plan[:throw] if re.match(r"(planEntities|reach|explosive|planClock) =",
                                                                   line)])


class TickTests(unittest.TestCase):
    def test_every_tick_bound_is_max_ticks(self):
        """One constant, 240000, where there were thirteen 72000s and an
        unbounded wait: no 72000 is left in code, and every bound a step's
        ticks, timeout, settle or every is checked against is it."""
        self.assertIn("static final int MAX_TICKS = 240000;", EXECUTION)
        self.assertNotIn("72000", CODE)
        bounds = re.findall(r'integer\([^;]*?"(ticks|timeout|settle|every)"[^;]*?\)', CODE)
        self.assertTrue(bounds)
        for call in re.finditer(r'integer\(([^;]*?)"(ticks|timeout|settle|every)"([^;]*?)\);', CODE):
            with self.subTest(call=call.group(0)):
                self.assertIn("MAX_TICKS", call.group(0))
        check = _code(_one(COPIES, "void check(JsonObject step) {"))
        self.assertIn('case "wait" -> integer(step.get("ticks"), "ticks", 1, MAX_TICKS);', check)
        self.assertIn("Execution.integer(step.get(\"ticks\"), \"ticks\", 1, Execution.MAX_TICKS);", RUN)


class OpTests(unittest.TestCase):
    def test_both_switches_name_step_ops_with_the_twelve_new_ones(self):
        label = re.compile(r'case\s+((?:"[a-z_]+"\s*,\s*)*"[a-z_]+")\s*->')
        new = {"spawn", "player", "hurt", "use_item", "ride", "effect", "raid", "place", "biome",
               "structure", "count", "discard"}
        self.assertLessEqual(new, set(gh.STEP_OPS))
        self.assertEqual(gh.RESERVED_OPS, {})
        for method in ("void check(JsonObject step) {", "Hold perform(JsonObject step, long now) {"):
            with self.subTest(method=method):
                ops = set()
                for found in label.findall(_code(_one(COPIES, method))):
                    ops.update(re.findall(r'"([a-z_]+)"', found))
                self.assertEqual(ops, set(gh.STEP_OPS))
        self.assertIn("static final Map<String, String> RESERVED = Map.of();", CODE)

    def test_the_entity_ops_need_the_entities_field(self):
        needs = _code(_one(COPIES, "static String needsEntities(JsonObject step, String op) {"))
        self.assertIn('case "count", "discard", "hurt", "ride", "spawn", "use_item", "player", "raid" -> {',
                      needs)
        check = _code(_one(COPIES, "void check(JsonObject step) {"))
        self.assertLess(check.index("needsEntities(step, op)"), check.index("switch (op) {"))
        self.assertIn("if (needs != null && !planEntities) {", check)

    def test_protocol_one_has_the_three_abs_forms_on_one_implementation(self):
        """Rule 4: ``spawn_abs``, ``discard_abs`` and ``hurt_abs`` join
        protocol 1, each handing absolute cells to the one implementation
        protocol 2's op uses, as ``put_abs`` hands ``Contents.put``."""
        perform = _code(_one(RUN, "void perform(long tick, JsonObject step) {"))
        shared = {"spawn_abs": "Copies.spawnAt(level, at, step, BlockPos.ZERO,",
                  "discard_abs": "Copies.discardAll(found);",
                  "hurt_abs": "Copies.hurtAll(level, Copies.absMatching(level, step),"}
        for op, call in shared.items():
            with self.subTest(op=op):
                arm = perform[perform.index(f'case "{op}" -> {{'):]
                arm = arm[:arm.index("\n                case ")]
                self.assertIn(call, arm)
        self.assertIn("Spawned spawned = spawnAt(level, at, step, copy.origin, finalize, freeWill, rebase);",
                      _code(_one(COPIES, "void spawn(JsonObject step, long now) {")))
        self.assertIn("discardAll(found);", _code(_one(COPIES, "void discard(JsonObject step, long now) {")))
        self.assertIn("hurtAll(level, matching(copy, step),",
                      _code(_one(COPIES, "void hurt(JsonObject step, long now) {")))
        spawn_abs = perform[perform.index('case "spawn_abs" -> {'):perform.index('case "discard_abs" -> {')]
        self.assertIn("Copies.explosiveEntities(tag, explosives, \"spawn_abs\");", spawn_abs)
        self.assertIn("protocol 1 has no fuse guard", spawn_abs)

    def test_a_spawn_echoes_what_its_mob_was_handed(self):
        spawn = _code(_one(COPIES, "void spawn(JsonObject step, long now) {"))
        self.assertIn('event.addProperty("free_will", freeWill);', spawn)
        self.assertIn('event.addProperty("finalize", finalize);', spawn)

    def test_a_spawn_keys_the_riders_its_own_tag_made(self):
        """D7's ``fresh`` is what arrived, so a rider a spawn's own tag made
        is keyed with its root, ``<root key>/<n>`` from 1 in
        ``getIndirectPassengers`` order, as ``bindPlaced`` keys a placed
        vehicle's riders: the sweep counts it ``keyed`` and a snapshot reads
        its key. They are read off the entity before ``finalizeSpawn``, so a
        rider the game adds there stays fresh, and listed under the event's
        ``riders`` only where there is one, so a spawn of none records what
        it did."""
        spawn = _code(_one(COPIES, "void spawn(JsonObject step, long now) {"))
        bound = spawn.index("copy.bind(key, spawned.entity());")
        loop = spawn.index("for (Entity rider : spawned.riders()) {")
        self.assertLess(bound, loop)
        self.assertIn('String riderKey = key + "/" + ++n;', spawn[loop:])
        self.assertIn("copy.bind(riderKey, rider);", spawn[loop:])
        self.assertIn('if (!riders.isEmpty()) {\n                    event.add("riders", riders);', spawn)
        # Its signature wraps, so it is read from the signature to the
        # method's closing brace.
        start = COPIES.index("static Spawned spawnAt(ServerLevel level, BlockPos at,")
        spawn_at = _code(COPIES[start:COPIES.index("\n        }\n", start)])
        read = spawn_at.index("entity.getIndirectPassengers().forEach(riders::add);")
        self.assertLess(spawn_at.index("if (entity == null) {"), read)
        self.assertLess(read, spawn_at.index("mob.finalizeSpawn("))
        self.assertLess(read, spawn_at.index("level.tryAddFreshEntityWithPassengers(entity)"))
        self.assertIn("return new Spawned(entity, List.copyOf(riders), null);", spawn_at)

    def test_the_structure_piece_is_borrowed_and_says_why(self):
        self.assertEqual(CODE.count("new NetherFortressPieces.BridgeStraight("), 1)
        at = TEXT.index("void addStructure(JsonObject step, long now) {")
        comment = TEXT[TEXT.rfind("\n\n", 0, at):at]
        self.assertIn("BuiltInRegistries.STRUCTURE_PIECE", comment)
        self.assertIn("never placed", comment)


class SweepTests(unittest.TestCase):
    def test_the_sweep_discards_every_key_it_finds_alive(self):
        """After the claim is swept, each key still alive is listed under
        ``escaped`` with its cell and then discarded with what rides it;
        ``swept`` is ``keyed``, ``fresh`` and ``alive``, the last a second
        look-up of every key after the discards."""
        sweep = _code(_one(COPIES, "void sweep() {"))
        escaped = sweep.index("copy.escaped.add(escape);")
        # Listed whole before any is discarded, so a keyed rider is listed
        # whichever way its key sorts against its vehicle's.
        self.assertLess(escaped, sweep.index("escapes.add(entity);"))
        self.assertLess(sweep.index("escapes.add(entity);"), sweep.index("for (Entity entity : escapes) {"))
        self.assertNotIn("discardWithPassengers(entity, copy.made);",
                         sweep[sweep.index("copy.escaped = new JsonArray();"):
                               sweep.index("for (Entity entity : escapes) {")])
        # What the per-call guard (D8) listed is kept: the list is made only
        # where none was.
        self.assertIn("if (copy.escaped == null) {\n                        copy.escaped = new JsonArray();",
                      sweep)
        self.assertLess(escaped, sweep.index("discardWithPassengers(entity, copy.made);", escaped))
        alive = sweep.index("int alive = 0;")
        self.assertLess(sweep.index("discardWithPassengers(entity, copy.made);", escaped), alive)
        self.assertIn("if (copy.entity(key) != null) {", sweep[alive:])
        for key in ('"keyed"', '"fresh"', '"alive"'):
            with self.subTest(key=key):
                self.assertIn(f"copy.swept.add{'Property' if key == chr(34) + 'alive' + chr(34) else ''}"
                              f"({key}, ", sweep)
        riders = _code(_one(COPIES, "static List<Entity> tree(Entity entity) {"))
        self.assertLess(riders.index("rider.stopRiding();"), riders.index("gone.add(0, entity);"))
        self.assertIn("rider instanceof Player", riders)

    def test_a_discard_makes_nothing_and_takes_what_it_made(self):
        """P-spike's second attempt: ``Entity.discard`` destroys
        (``RemovalReason.DISCARDED``), so a chest cart swept at rest in its
        claim dropped its 1,727 ingots as about 100 item entities into the
        claim just swept, and the forced margin's pass counted them as
        strays. Every discard the sweep and the escape guard make goes
        through ``discardWithPassengers``, which empties each container of
        a tree before any of it is discarded and then takes, round by round
        and bounded, whatever is new near what it discarded, counting it
        into the copy's ``made``; the sweep writes ``made`` where it is not
        empty, the name ``probe_machines.made_of`` reads, and never counts
        it as keyed, fresh or strays."""
        each = _code(_one(COPIES, "static void discardEach(List<Entity> tree) {"))
        self.assertIn("if (each instanceof ContainerEntity container) {", each)
        cleared = each.index("container.clearChestVehicleContent();")
        # Every container of the tree is emptied before any of it goes, so
        # a rider's discard cannot drop a vehicle's stacks.
        self.assertLess(cleared, each.index("each.discard();"))
        self.assertEqual(each.count("for (Entity each : tree) {"), 2)
        self.assertIn("import net.minecraft.world.entity.vehicle.ContainerEntity;", TEXT)
        discard = _code(_one(COPIES, "static List<Entity> discardWithPassengers(Entity entity, "
                                     "TreeMap<String, Integer> made) {"))
        look = discard.index("before.addAll(level.getEntities((Entity) null, around, e -> true));")
        gone = discard.index("discardEach(batch);", look)
        after = discard.index("e -> !before.contains(e) && !(e instanceof Player))) {")
        self.assertLess(look, gone)
        self.assertLess(gone, after)
        self.assertIn("around = around.inflate(MADE_REACH);", discard)
        self.assertIn("if (round > MADE_ROUNDS) {", discard)
        # What a later round takes is counted as made; the first round's
        # trees are what the caller counts, and nothing else is returned.
        self.assertIn("if (round > 0) {\n                    for (Entity each : batch) {\n"
                      "                        made.merge(", _one(COPIES, "static List<Entity> "
                                                                 "discardWithPassengers(Entity entity, "
                                                                 "TreeMap<String, Integer> made) {"))
        self.assertIn("return gone;", discard)
        self.assertNotIn(".discard();", discard)
        # Every discard of a copy's entities, the sweep's three and the
        # guard's, counts into that copy's made; none discards bare.
        sweep = _code(_one(COPIES, "void sweep() {"))
        guard = _code(_one(COPIES, "void escapes(long now) {"))
        self.assertEqual(sweep.count("discardWithPassengers(entity, copy.made)"), 3)
        self.assertEqual(guard.count("discardWithPassengers(entity, copy.made)"), 1)
        self.assertEqual(_code(COPIES).count("discardWithPassengers("), 5)
        self.assertIn('if (!copy.made.isEmpty()) {\n                        copy.swept.add("made", '
                      'Contents.json(copy.made));', sweep)
        self.assertLess(sweep.index("int alive = 0;"), sweep.index('copy.swept.add("made", '))
        self.assertIn("final TreeMap<String, Integer> made = new TreeMap<>();",
                      _class(TEXT, "Copy"))
        pm = _load("probe_machines")
        self.assertEqual(pm.made_of({"made": {"minecraft:item": 100}}, "copy"),
                         {"minecraft:item": 100})
        self.assertEqual(pm.made_of({"strays": {"minecraft:item": 1}}, "copy"), {})


    def test_a_reach_sweeps_its_forced_chunks_past_the_claim_as_strays(self):
        """P-spike: a reach forces whole chunks, wider than the claim, and
        a raid put its wave there, where nothing that reads the claim saw
        it. Under a reach alone, after the claim's sweep and before the
        keys are listed, the sweep takes what stands in the chunk-aligned
        bounds of the claim at any height, each tree holding no key, and
        counts it under ``strays``, the name ``probe_machines.strays_of``
        reads; at reach 0 it writes no ``strays``."""
        sweep = _code(_one(COPIES, "void sweep() {"))
        claim = sweep.index("AABB.of(copy.reachBox)")
        margin = sweep.index("if (reach > 0) {")
        listing = sweep.index("copy.escaped = new JsonArray();")
        self.assertLess(claim, margin)
        self.assertLess(margin, listing)
        part = sweep[margin:listing]
        for bound in ("(copy.reachBox.minX() >> 4) * 16.0", "(copy.reachBox.minZ() >> 4) * 16.0",
                      "((copy.reachBox.maxX() >> 4) + 1) * 16.0",
                      "((copy.reachBox.maxZ() >> 4) + 1) * 16.0",
                      "level.getMinY() - 64.0", "level.getMaxY() + 65.0"):
            with self.subTest(bound=bound):
                self.assertIn(bound, part)
        self.assertIn("e -> !(e instanceof Player)", part)
        self.assertIn("if (entity.isRemoved() || entity.isPassenger()) {", part)
        self.assertIn("holdsKey |= copy.key(rider) != null;", part)
        self.assertIn("strays.merge(", part)
        self.assertIn('if (strays != null) {\n                        copy.swept.add("strays", '
                      'Contents.json(strays));', sweep)
        self.assertIn("TreeMap<String, Integer> strays = null;", sweep)
        pm = _load("probe_machines")
        self.assertEqual(pm.strays_of({"strays": {"minecraft:pillager": 2}}, "copy"),
                         {"minecraft:pillager": 2})


class ReadTests(unittest.TestCase):
    def test_no_poi_or_spawning_read(self):
        self.assertIn('static final List<String> EXTRA_READS = List.of("player", "raid", "mobs", "biome", '
                      '"fluid");', CODE)
        for gone in ("SPIKE_READS", "recordSpike", "spikeRecord", "PoiType", "getPoiManager",
                     "getLastSpawnState().getSpawnableChunkCount", '"poi"', '"spawning"'):
            with self.subTest(gone=gone):
                self.assertNotIn(gone, CODE)
        record = _code(_one(COPIES, "void recordExtra(JsonObject step, long now) {"))
        reads = re.findall(r'step\.has\("([a-z_]+)"\)', record)
        self.assertEqual([read for read in reads if read != "at"], ["player", "raid", "mobs", "biome", "fluid"])

    def test_the_extra_reads_are_scenario_s(self):
        """Every read ``scenario.Read`` compiles to is one the driver takes,
        and no other."""
        reads = re.search(r'EXTRA_READS = List\.of\(([^;]*)\);', CODE).group(1)
        self.assertEqual(set(re.findall(r'"([a-z_]+)"', reads)), set(scenario._READS))

    def test_the_fluid_read_is_the_fluid_state_at_its_cell(self):
        """D10: ``record {fluid: true, at}`` adds ``fluid`` with the state's
        id, amount and whether it is a source, read off
        ``Level.getFluidState`` under its ``has("fluid")`` arm, which takes
        its cell from ``at`` as every read but the player's does."""
        record = _code(_one(COPIES, "void recordExtra(JsonObject step, long now) {"))
        arm = record[record.index('} else if (step.has("fluid")) {'):]
        self.assertIn("level.getFluidState(at);", arm)
        for key, value in (("id", 'BuiltInRegistries.FLUID.getKey(fluid.getType()).toString()'),
                           ("amount", "fluid.getAmount()"), ("source", "fluid.isSource()")):
            with self.subTest(key=key):
                self.assertIn(f'json.addProperty("{key}", {value});', arm)
        self.assertIn('event.add("fluid", json);', arm)
        check = _statements(_one(COPIES, "void checkExtraRecord(JsonObject step) {"))
        self.assertIn('reachable(step.get("at"), "at");', check)


def _needs_entities() -> dict:
    """``needsEntities``' switch as ``{op: keywords}``: an op whose arm
    returns ``"op " + op`` needs the field whatever it names (an empty set),
    any other op the fields its arm tests with ``has()``."""
    needs = _code(_one(COPIES, "static String needsEntities(JsonObject step, String op) {"))
    arms = list(re.finditer(r'case\s+((?:"[a-z_]+"\s*,\s*)*"[a-z_]+")\s*->', needs))
    found = {}
    for n, arm in enumerate(arms):
        end = arms[n + 1].start() if n + 1 < len(arms) else needs.index("default ->", arm.end())
        body = needs[arm.end():end]
        keywords = (frozenset() if 'return "op " + op;' in body
                    else frozenset(re.findall(r'\.has\("([a-z_]+)"\)', body)))
        for op in re.findall(r'"([a-z_]+)"', arm.group(1)):
            found[op] = keywords
    return found


class EntityReadTests(unittest.TestCase):
    """S2's D4 and D5, and the two lists the scenario format holds equal to
    the driver's: what needs ``"entities": true`` (``scenario.ENTITY_OPS``
    against ``needsEntities``) and what explodes (``scenario.EXPLOSIVES``
    against the driver's three lists)."""

    def test_entity_ops_are_needs_entities(self):
        self.assertEqual(_needs_entities(), dict(scenario.ENTITY_OPS))

    def test_the_three_s2_branches_need_entities(self):
        needs = _needs_entities()
        self.assertEqual(needs["still"], {"entities"})
        self.assertEqual(needs["wait_until"], {"entities", "entity"})
        self.assertEqual(needs["record"], {"entity"})

    def test_explosives_are_the_drivers_lists(self):
        for kind, name in (("types", "EXPLOSIVE_TYPES"), ("blocks", "EXPLOSIVE_BLOCKS"),
                           ("items", "EXPLOSIVE_ITEMS")):
            with self.subTest(kind=kind):
                listed = re.search(rf"static final Set<String> {name} = Set\.of\(([^;]*)\);", CODE)
                self.assertIsNotNone(listed, name)
                self.assertEqual(set(re.findall(r'"([a-z0-9_:]+)"', listed.group(1))),
                                 set(scenario.EXPLOSIVES[kind]))

    def test_a_keyed_entity_is_read_from_the_first_statement(self):
        """``record``, ``waitUntil`` and ``still`` each hand a step naming
        the new field to a method of its own as their first statement, so
        the pristine body below it is untouched."""
        for signature, first in (
                ("void record(JsonObject step, long now) {",
                 ['if (step.has("entity")) {', "recordEntity(step, now);", "return;", "}"]),
                ("Hold waitUntil(JsonObject step, long now) {",
                 ['if (step.has("entity")) {', "return waitUntilEntity(step, now);", "}"]),
                ("Hold still(JsonObject step, long now) {",
                 ['if (step.has("entities")) {', "return stillEntities(step, now);", "}"])):
            with self.subTest(signature=signature):
                self.assertEqual(_statements(_one(COPIES, signature))[:len(first)], first)

    def test_an_entity_holds_counts_a_container_and_finds_none_without_a_fault(self):
        """D4: a keyed entity's items are summed as a block container's, a
        key bound to no live Container reads ``found: null`` -- the copy's
        finding, never ``fault(``."""
        items = _statements(_one(COPIES, "static TreeMap<String, Integer> entityItems(Entity entity) {"))
        self.assertEqual(items[0], "if (!(entity instanceof Container container)) {")
        self.assertIn("totals.merge(Contents.id(stack), stack.getCount(), Integer::sum);", items)
        for signature in ("TreeMap<String, Integer> keyedItems(Copy copy, String key) {",
                          "void observeEntity(Copy copy, String key, JsonObject event) {",
                          "void recordEntity(JsonObject step, long now) {",
                          "Hold waitUntilEntity(JsonObject step, long now) {"):
            with self.subTest(signature=signature):
                self.assertNotIn("fault(", _code(_one(COPIES, signature)))
        observe = _code(_one(COPIES, "void observeEntity(Copy copy, String key, JsonObject event) {"))
        self.assertIn('event.add("found", items == null ? JsonNull.INSTANCE', observe)
        wait = _statements(_one(COPIES, "Hold waitUntilEntity(JsonObject step, long now) {"))
        self.assertIn("boolean fromStep = windowFromStep(step, false);", wait)
        self.assertIn("boolean held = items != null && Contents.matches(items, holds);", wait)

    def test_an_entity_condition_and_record_are_checked(self):
        condition = _code(_one(COPIES, "void condition(JsonObject condition, boolean stateOnly) {"))
        arm = condition[condition.index('if (condition.has("entity")) {'):]
        self.assertIn('Set.of("entity", "holds", "op", "timeout", "label", "window").contains(key)', arm)
        self.assertIn('asked(condition.get("holds"), "holds");', arm)
        self.assertLess(condition.index('if (condition.has("entity")) {'),
                        condition.index('boolean box = condition.has("from") || condition.has("to");'))
        check = _code(_one(COPIES, "void check(JsonObject step) {"))
        self.assertIn('} else if (step.has("entity")) {\n                        checkEntityRecord(step);', check)
        self.assertIn('if (step.has("entities")) {\n                        stillEntityTypes(step);', check)

    def test_a_still_over_entities_asks_rest_and_position(self):
        """D5: each entity of the named types in the copy's claim is
        resting and within 1/1024 of a block of the reading before, one the
        reading before did not find counting as moving; the event adds
        ``entities_moving``."""
        moving = _code(_one(COPIES, "int entitiesMoving(Copy copy, List<String> types, Map<UUID, Vec3> "
                                    "before) {"))
        self.assertIn("AABB.of(copy.reachBox)", moving)
        self.assertIn("double near = 1.0 / 1024;", moving)
        self.assertIn("if (!resting(entity) || was == null || Math.abs(pos.x - was.x) > near", moving)
        still = _statements(_one(COPIES, "Hold stillEntities(JsonObject step, long now) {"))
        self.assertIn("boolean quiet = moving == 0 && pending == 0 && entitiesMoving == 0;", still)
        self.assertIn('events[i].addProperty("entities_moving", entitiesMoving);', still)



class EscapeGuardTests(unittest.TestCase):
    """S2's D8: under ``entities``, each call takes out every keyed entity
    that has left its copy's claim, there and then, with what rides it."""

    def test_the_guard_runs_once_a_call_under_entities_before_any_step(self):
        call = _statements(_one(COPIES, "void call(long tick) {"))
        at = call.index("escapes(now);")
        self.assertEqual(call[at - 1:at + 2], ["if (planEntities) {", "escapes(now);", "}"])
        self.assertLess(call.index("guard(now);"), at)
        self.assertLess(at, call.index("advance(now);"))
        self.assertLess(at, call.index("sampleDue(now);"))
        self.assertEqual(CODE.count("escapes(now);"), 1)

    def test_an_escape_is_an_event_listed_with_its_tick_and_discarded_with_its_riders(self):
        guard = _code(_one(COPIES, "void escapes(long now) {"))
        self.assertIn("Entity entity = copy.entity(key);", guard)
        self.assertIn("if (entity == null || copy.reachBox.isInside(entity.blockPosition())) {", guard)
        self.assertIn("escaped(copy, key, entity, null, now);", guard)
        one = _code(_one(COPIES, "void escaped(Copy copy, String key, Entity entity, String riding, long now) {"))
        event = one.index('JsonObject event = event(now, "escaped");')
        for line in ('event.addProperty("key", key);', 'event.add("cell", copy.cellOf(entity));',
                     "copy.events.add(event);", 'escape.addProperty("tick", now);', "copy.escaped.add(escape);"):
            with self.subTest(line=line):
                self.assertLess(event, one.index(line))
        # Every key outside is listed before any is discarded, and each is
        # discarded with what rides it, never faulted.
        listed = guard.index("outside.add(entity);")
        discard = guard.index("discardWithPassengers(entity, copy.made);")
        self.assertLess(listed, guard.index("for (Entity entity : outside) {"))
        self.assertLess(guard.index("for (Entity entity : outside) {"), discard)
        self.assertNotIn("fault(", guard)
        self.assertNotIn(".discard()", guard)

    def test_a_keyed_rider_still_inside_is_listed_with_its_vehicle(self):
        # A vehicle a block under the claim's floor takes its rider with it
        # though the rider's own cell is inside: the rider is listed, its
        # vehicle's key beside it, before anything is discarded.
        guard = _code(_one(COPIES, "void escapes(long now) {"))
        riders = guard.index("for (Entity rider : vehicle.getIndirectPassengers()) {")
        self.assertLess(guard.index("escaped(copy, key, entity, null, now);"), riders)
        self.assertIn("if (key != null && !rider.isRemoved() && !outside.contains(rider)) {", guard)
        self.assertLess(riders, guard.index("escaped(copy, key, rider, copy.key(vehicle), now);"))
        self.assertLess(guard.index("outside.add(rider);"), guard.index("for (Entity entity : outside) {"))
        one = _code(_one(COPIES, "void escaped(Copy copy, String key, Entity entity, String riding, long now) {"))
        self.assertEqual(one.count("if (riding != null) {"), 2)
        self.assertIn('event.addProperty("riding", riding);', one)
        self.assertIn('escape.addProperty("riding", riding);', one)

    def test_the_end_sweep_keeps_what_the_guard_listed(self):
        sweep = _code(_one(COPIES, "void sweep() {"))
        self.assertEqual(sweep.count("copy.escaped = new JsonArray();"), 1)
        made = sweep.index("copy.escaped = new JsonArray();")
        self.assertEqual(sweep[sweep.rindex("if (", 0, made):made].split("\n")[0].strip(),
                         "if (copy.escaped == null) {")


class GrowthPropsTests(unittest.TestCase):
    """S2's D14: a growth's ``until`` takes ``props`` beside its block, in
    protocol 2 and in protocol 1's ``random_tick_abs``, ended by the test a
    condition's props gets."""

    def test_the_check_takes_props_and_holds_them_to_the_block(self):
        check = _code(_one(COPIES, "void check(JsonObject step) {"))
        arm = check[check.index('case "random_tick" -> {'):check.index('case "still" -> {')]
        self.assertIn('if (!key.equals("at") && !key.equals("block") && !key.equals("props")) {', arm)
        self.assertIn('if (until.has("props")) {\n                            Growth.props(string(until, "block"), '
                      'until.get("props"), "random_tick");', arm)
        props = _code(_one(TEXT, "static void props(String block, JsonElement element, String what) {"))
        for line in ("definition.getProperty(entry.getKey());", "if (property == null) {",
                     "if (!ownName(property, value.getAsString())) {",
                     "if (!value.isJsonPrimitive() || !value.getAsJsonPrimitive().isString()) {"):
            with self.subTest(line=line):
                self.assertIn(line, props)

    def test_a_props_value_is_taken_only_by_the_propertys_own_name_of_it(self):
        # IntegerProperty.getValue is Integer.parseInt (javap 26.4), so "03"
        # parses to 3, whose name is "3", and Execution.holds, which compares
        # names, would never end the growth: such a spelling is refused.
        own = _code(_one(TEXT, "static <T extends Comparable<T>> boolean ownName(Property<T> property, "
                               "String given) {"))
        self.assertIn("Optional<T> parsed = property.getValue(given);", own)
        self.assertIn("return parsed.isPresent() && property.getName(parsed.get()).equals(given);", own)
        props = _code(_one(TEXT, "static void props(String block, JsonElement element, String what) {"))
        self.assertNotIn(".isEmpty()) {\n                    throw new IllegalArgumentException(what + \": \" + block + \"'s",
                         props)
        self.assertNotIn("property.getValue(", props)

    def test_a_growth_with_props_ends_by_the_conditions_test(self):
        tick = _statements(_one(TEXT, "boolean tick(ServerLevel level, long now) {"))
        at = tick.index("if (withProps != null) {")
        self.assertEqual(tick[at + 1], "return until != null && Execution.holds(level.getBlockState(until), "
                                       "withProps);")
        self.assertLess(tick.index("state.randomTick(level, pos, level.getRandom());"), at)
        record = _code(_one(TEXT, "record Growth("))
        self.assertIn("this(cells, end, until, block, null);", record)

    def test_both_protocols_hand_the_until_on_only_where_it_names_props(self):
        tick = _statements(_one(COPIES, "void randomTick(JsonObject step, long now) {"))
        at = tick.index('if (asked != null && asked.has("props")) {')
        self.assertTrue(tick[at + 1].startswith("growths.add(new Growth("))
        self.assertTrue(tick[at + 1].endswith("now + ticks, until, block, asked));")
                        or tick[at + 2] == "now + ticks, until, block, asked));")
        abs_arm = _code(_one(RUN, 'case "random_tick_abs" -> {'))
        self.assertIn('if (asked.has("props")) {\n                            Growth.props(block, asked.get("props"), '
                      '"random_tick_abs");\n                            withProps = asked;', abs_arm)
        self.assertIn("growths.add(new Growth(Growth.box(from, to), tick + ticks, until, block, withProps));",
                      abs_arm)


class TurnTests(unittest.TestCase):
    """S2's D15: the executions of an input planned ``clock`` run one at a
    time, the turn taken before placement and handed on in ``finish()``'s
    ``finally``, whatever ended the execution."""

    def test_a_run_joins_its_inputs_turns_only_under_clock(self):
        plan = _statements(_one(COPIES, "void readPlan(JsonObject json) {"))
        at = plan.index("if (planClock) {")
        self.assertEqual(plan[at:at + 3], ["if (planClock) {",
                                           "TURNS.computeIfAbsent(input.id, id -> new TreeSet<>()).add(run);",
                                           "}"])
        self.assertLess(plan.index("planClock = clock;"), at)
        self.assertEqual(CODE.count("TURNS.computeIfAbsent("), 1)

    def test_the_turn_is_the_lowest_unfinished_run_and_is_kept_once_taken(self):
        turn = _statements(_one(COPIES, "boolean myTurn(long tick) {"))
        self.assertEqual(turn[0], "if (turnNanos == 0) {")
        self.assertIn("if (TURN_HELD.containsKey(input.id) || runs == null || runs.isEmpty() || runs.first() "
                      "!= run) {", turn)
        self.assertIn("TURN_HELD.put(input.id, run);", turn)
        self.assertIn("turnNanos = System.nanoTime();", turn)
        self.assertEqual(turn.count('awaited.addProperty("turn_waited", tick);'), 2)
        self.assertEqual(turn[-1], "return true;")

    def test_the_turn_waits_before_placement_and_charges_the_await_from_it(self):
        call = _statements(_one(COPIES, "void call(long tick) {"))
        self.assertEqual(call[:4], ["if (!placed) {", "if (planClock && !myTurn(tick)) {", "return;", "}"])
        self.assertIn("double seconds = planClock ? turnSeconds() : seconds();", call)
        self.assertLess(call.index("double seconds = planClock ? turnSeconds() : seconds();"),
                        call.index("} else if (seconds > awaitSeconds) {"))
        self.assertEqual(CODE.count("myTurn("), 2)
        placed = call.index("advance(0);")
        self.assertEqual(call[placed + 4:placed + 7], ["if (planClock) {", "stampClock();", "}"])

    def test_the_turn_is_handed_on_by_run_and_let_go(self):
        hand = _statements(_one(COPIES, "void handOn() {"))
        self.assertEqual(hand[:3], ["if (!planClock) {", "return;", "}"])
        for line in ("runs.remove(run);", "TURNS.remove(input.id);", "TURN_HELD.remove(input.id);"):
            with self.subTest(line=line):
                self.assertIn(line, hand)
        self.assertIn("if (held != null && held == run) {", hand)


class PlayerReadTests(unittest.TestCase):
    """S2's D16: the player read carries no ``ticked`` and gains
    ``effects``, each active effect by its id with its amplifier and
    duration."""

    def test_the_player_read_holds_its_effects(self):
        record = _code(_one(COPIES, "void recordExtra(JsonObject step, long now) {"))
        arm = record[record.index('if (step.has("player")) {'):record.index('} else if (step.has("raid")) {')]
        self.assertIn('json.add("effects", effects(player));', arm)
        self.assertNotIn("ticked", arm)
        effects = _code(_one(COPIES, "static JsonObject effects(ServerPlayer player) {"))
        for line in ("for (MobEffectInstance instance : player.getActiveEffects()) {",
                     'json.addProperty("amplifier", instance.getAmplifier());',
                     'json.addProperty("duration", instance.getDuration());',
                     "found.put(instance.getEffect().getRegisteredName(), json);",
                     "TreeMap<String, JsonObject> found = new TreeMap<>();"):
            with self.subTest(line=line):
                self.assertIn(line, effects)



class RaidErrorTests(unittest.TestCase):
    """The driver writes no raid error, so DESIGN 2.5's ``raid: <error>``
    trip, which ``probe_machines.copy_trips`` reads, is reserved: the
    ``raid`` op records the raid or null and ``is_village``, and a copy with
    no player stood writes no event and faults through ``playerOf``; the
    ``raid`` read records the same two. A driver that comes to write an
    ``error`` there changes this pin and gate 9's trips with it, on
    purpose."""

    def test_the_raid_op_writes_the_raid_or_null_and_no_error(self):
        raid = _code(_one(COPIES, "void raid(JsonObject step, long now) {"))
        self.assertIn('ServerPlayer player = playerOf(copy, "raid");', raid)
        self.assertIn('event.add("raid", raid == null ? JsonNull.INSTANCE : raidJson(copy, raid));', raid)
        self.assertIn('event.addProperty("is_village", level.isVillage(at));', raid)
        # No player: playerOf faults the copy and the loop writes no event.
        self.assertLess(raid.index("if (player == null) {"), raid.index('event(now, "raid")'))
        self.assertNotIn('"error"', raid)
        self.assertNotIn('"errors"', raid)

    def test_the_raid_read_writes_no_error(self):
        record = _code(_one(COPIES, "void recordExtra(JsonObject step, long now) {"))
        arm = record[record.index('} else if (step.has("raid")) {'):record.index('} else if (step.has("mobs")) {')]
        self.assertIn('event.add("raid", raid == null ? JsonNull.INSTANCE : raidJson(copy, raid));', arm)
        self.assertNotIn('"error"', arm)
        self.assertNotIn('"errors"', arm)

    def test_no_player_faults_the_copy(self):
        player_of = _statements(_one(COPIES, "ServerPlayer playerOf(Copy copy, String op) {"))
        self.assertEqual(player_of, [
            "if (copy.player == null || copy.player.isRemoved()) {",
            'fault(op + ": copy " + copy.label + ": no player stands");',
            "return null;",
            "}",
            "return copy.player;"])


class StimulusTests(unittest.TestCase):
    """Each op ``scenario.STIMULI`` names whose arm of the step switch is one
    call sets the copy's last stimulus there, so the windows after it count
    from it, as DESIGN 2.1's table says and ``probe_machines._assess``
    reads. ``effect`` set none until S6's check found the driver and the
    design apart; held here so that it stays one."""

    def test_every_called_stimulus_sets_the_last_stimulus(self):
        perform = _code(_one(COPIES, "Hold perform(JsonObject step, long now) {"))
        checked = set()
        for step in scenario.STIMULI:
            arm = re.search(r'case "%s" -> (\w+)\(step, now\);' % re.escape(step.op), perform)
            if arm is None:
                continue
            method = arm.group(1)
            (signature,) = {match.group(0) for match in re.finditer(
                r"\w+ %s\(JsonObject step, long now\) \{" % method, COPIES)}
            with self.subTest(op=step.op, method=method):
                self.assertIn("copy.lastStimulus = now;", _code(_one(COPIES, signature)))
            checked.add(step.op)
        self.assertTrue({"effect", "ride", "raid", "spawn", "hurt", "use_item", "discard",
                         "place"} <= checked, sorted(checked))


class SetupStimulusTests(unittest.TestCase):
    """``biome`` and ``structure`` set the copy's last stimulus in the
    driver, while ``scenario.STIMULI``, the steps that work a machine, names
    neither: ``Biome`` and ``Structure`` are setup (``scenario._SETUP``),
    held before the wake outside the bench. Left so on purpose (S10's
    finding, refused as an alignment and documented in the driver's comment
    on its stimuli): the window a fill starts is the one ``probe_machines``'
    judge counts too, since its arms for the two set its last stimulus as
    the driver does, and ``_window_origin`` refuses an event whose ``since``
    is not the judge's. Moving either side alone would break that, so each
    side is held here."""

    def test_the_driver_counts_both_fills_as_the_last_stimulus(self):
        perform = _code(_one(COPIES, "Hold perform(JsonObject step, long now) {"))
        for op, method in (("biome", "fillBiome"), ("structure", "addStructure")):
            with self.subTest(op=op):
                self.assertIn('case "%s" -> %s(step, now);' % (op, method), perform)
                self.assertIn("copy.lastStimulus = now;",
                              _code(_one(COPIES, "void %s(JsonObject step, long now) {" % method)))

    def test_scenario_holds_both_as_setup_and_neither_as_a_stimulus(self):
        for kind in (scenario.Biome, scenario.Structure):
            with self.subTest(step=kind.__name__):
                self.assertIn(kind, scenario._SETUP)
                self.assertNotIn(kind, scenario.STIMULI)
                self.assertFalse(kind.stimulus)
                self.assertNotIn(kind.op, scenario._STIMULUS_OPS)

    def test_the_judge_sets_its_last_stimulus_at_both(self):
        import ast

        with open(os.path.join(_TOOLS, "probe_machines.py"), encoding="utf-8") as handle:
            tree = ast.parse(handle.read())

        def kinds(test) -> set:
            if not (isinstance(test, ast.Call) and isinstance(test.func, ast.Name)
                    and test.func.id == "isinstance" and len(test.args) == 2):
                return set()
            named = test.args[1]
            elts = named.elts if isinstance(named, ast.Tuple) else [named]
            return {e.id for e in elts if isinstance(e, ast.Name)}

        def sets_last(body) -> bool:
            return any(isinstance(node, ast.Assign)
                       and [getattr(t, "id", None) for t in node.targets] == ["last"]
                       and getattr(node.value, "id", None) == "tick"
                       for node in body)

        counted = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.If) and sets_last(node.body):
                counted |= kinds(node.test)
        self.assertLessEqual({"Biome", "Structure"}, counted, sorted(counted))

    def test_the_driver_says_why(self):
        self.assertIn("biome and\n    // structure set the last stimulus here though scenario.STIMULI",
                      TEXT)
        self.assertIn("SetupStimulusTests", TEXT)

# ---- The unplanned path, as a normal form.
#
# An input that names no plan field and no new step field (rule 2) takes, in
# each method below, the statements that are left once every block, arm,
# one-line ``if`` and ternary that such an input cannot enter is taken out.
# ``_unplanned`` takes them out by their conditions alone, never by their
# bodies, so a guard dropped or loosened leaves its statements in the normal
# form, which then differs from the pinned one. A condition is false for an
# unplanned input where every ``||`` disjunct holds an ``&&`` conjunct that
# is: a plan field (``planEntities``, ``planClock``, ``explosive``,
# ``reach > 0``), a local that is one of them or a new field's test
# (``special``, ``special(x)``, ``fromStep``), or a ``has()`` of a field no
# committed step carries (``_NEW_FIELDS``). A method may name more such
# terms, each with why no committed input makes it true. A guard written in
# any other words is a change to its method's pin, made on purpose.

_NEW_FIELDS = frozenset({"entity", "entities", "clock", "window", "fluid"})
_FALSE_NAMES = frozenset({"planEntities", "planClock", "explosive", "reach > 0", "special", "fromStep"})


def _marks(text: str):
    """``(index, char, depth)`` for each character of ``text`` outside its
    string and character literals; an opening bracket is at the depth
    outside it, and so is its closing one."""
    depth, quote, i = 0, None, 0
    while i < len(text):
        char = text[i]
        if quote:
            if char == "\\":
                i += 2
                continue
            if char == quote:
                quote = None
        elif char in "\"'":
            quote = char
        else:
            if char in ")]}":
                depth -= 1
            yield i, char, depth
            if char in "([{":
                depth += 1
        i += 1


def _split_top(text: str, op: str) -> list:
    parts, start = [], 0
    for i, char, depth in _marks(text):
        if depth == 0 and i >= start and text.startswith(op, i):
            parts.append(text[start:i].strip())
            start = i + len(op)
    parts.append(text[start:].strip())
    return parts


def _bare(term: str) -> str:
    """A term with any parentheses that wrap the whole of it taken off."""
    while term.startswith("(") and term.endswith(")"):
        if any(depth == 0 and char == ")" and i < len(term) - 1 for i, char, depth in _marks(term)):
            break
        term = term[1:-1].strip()
    return term


def _false_term(term: str, extra) -> bool:
    term = _bare(term)
    if term in _FALSE_NAMES or term in extra or re.fullmatch(r"special\(\w+\)", term):
        return True
    has = re.fullmatch(r'[\w.()"\[\]]+\.has\("(\w+)"\)', term)
    return bool(has) and has.group(1) in _NEW_FIELDS


def _false(condition: str, extra=()) -> bool:
    return all(any(_false_term(term, extra) for term in _split_top(disjunct, "&&"))
               for disjunct in _split_top(_bare(condition), "||"))


def _logical(lines: list) -> list:
    """Statement lines with every line whose parentheses stay open joined to
    the lines that close them, by one space."""
    out = []
    for line in lines:
        if out and sum(1 if char == "(" else -1 if char == ")" else 0
                       for _, char, _ in _marks(out[-1])) > 0:
            out[-1] += " " + line
        else:
            out.append(line)
    return out


def _fold(line: str, extra=()) -> str:
    """``line`` with every ternary whose condition is false for an unplanned
    input replaced by its else expression."""
    while True:
        marks = list(_marks(line))
        for n, (at, char, depth) in enumerate(marks):
            if char != "?" or line[at - 1:at + 2] != " ? ":
                continue
            start = 0
            for i, before, level in reversed(marks[:n]):
                if level < depth:
                    start = i + 1
                    break
                if level == depth and (before == "," or before == "=" and line[i - 1] not in "=!<>"
                                       and line[i + 1] != "="):
                    start = i + 1
                    break
            if line[start:at].strip().startswith("return "):
                start += line[start:].index("return ") + len("return ")
            nested, colon, end = 0, None, len(line)
            for i, after, level in marks[n + 1:]:
                if colon is None:
                    if level == depth and after == "?":
                        nested += 1
                    elif level == depth and after == ":" and line[i - 1:i + 2] == " : ":
                        if nested == 0:
                            colon = i
                        else:
                            nested -= 1
                elif level < depth or level == depth and after in ",;":
                    end = i
                    break
            if colon is None or not _false(line[start:at], extra):
                continue
            lead = line[:start]
            if lead and not lead.endswith((" ", "(")):
                lead += " "
            line = lead + line[colon + 2:end].strip() + line[end:]
            break
        else:
            return line


def _net(line: str) -> int:
    """The braces a line opens less those it closes, outside its literals."""
    return sum(1 if char == "{" else -1 if char == "}" else 0 for _, char, _ in _marks(line))


def _condition(line: str):
    """The condition of the ``if (`` in ``line`` and what follows it."""
    opened = line.index("if (") + len("if ")
    for i, char, depth in _marks(line[opened:]):
        if char == ")" and depth == 0:
            return line[opened + 1:opened + i], line[opened + i + 1:].strip()
    raise AssertionError(f"no closing parenthesis in {line!r}")


def _unplanned(lines: list, extra=()) -> list:
    """The statements of a body an unplanned input runs (see above): a false
    ``if`` block taken out with its body, an ``else`` after it unwrapped and
    an ``else if`` after it made the ``if``; a false ``else if`` arm taken
    out, the chain round it kept; a false one-line ``if`` taken out; and a
    false ternary folded to its else."""
    lines, out, i = _logical(lines), [], 0
    while i < len(lines):
        line = lines[i]
        arm = line.startswith("} else if (")
        if arm or line.startswith("if ("):
            condition, rest = _condition(line)
            if _false(condition, extra):
                if rest != "{":
                    i += 1
                    continue
                depth, j = 1, i + 1
                while not (depth == 1 and lines[j].startswith("}")):
                    depth += _net(lines[j])
                    j += 1
                end = lines[j]
                if arm:
                    i = j
                elif end == "}":
                    i = j + 1
                elif end == "} else {":
                    depth, k = 1, j + 1
                    while not (depth == 1 and lines[k] == "}"):
                        depth += _net(lines[k])
                        k += 1
                    lines[j:k + 1] = lines[j + 1:k]
                    i = j
                elif end.startswith("} else if ("):
                    lines[j] = end[len("} else "):]
                    i = j
                else:
                    raise AssertionError(f"a guarded block ends {end!r}")
                continue
        out.append(_fold(line, extra))
        i += 1
    return out


class NormalFormTests(unittest.TestCase):
    """The normal form itself, on Java written for it: what each guard form
    takes out, and that the same text with its guard gone keeps it."""

    def test_a_false_block_goes_and_its_else_stays(self):
        self.assertEqual(_unplanned([
            "a();", 'if (step.has("entity")) {', "b();", "if (c) {", "d();", "}", "} else {",
            "e();", "if (f) {", "g();", "}", "}", "h();"]),
            ["a();", "e();", "if (f) {", "g();", "}", "h();"])

    def test_a_false_head_hands_on_to_its_else_if(self):
        self.assertEqual(_unplanned(["if (special) {", "a();", "} else if (box) {", "b();", "} else {",
                                     "c();", "}"]),
                         ["if (box) {", "b();", "} else {", "c();", "}"])

    def test_a_false_arm_goes_and_the_chain_stays(self):
        self.assertEqual(_unplanned(["if (box) {", "a();", '} else if (step.has("entity")) {', "b();",
                                     "} else {", "c();", "}"]),
                         ["if (box) {", "a();", "} else {", "c();", "}"])

    def test_a_one_line_guard_and_a_ternary(self):
        self.assertEqual(_unplanned([
            "if (planClock && !myTurn()) return;",
            "boolean held = special ? specialHolds(copy, step) : holdsAt(cell, box, step);",
            "x = f(a, step.has(\"fluid\") ? 1 : planEntities || explosive ? 2 : 3);",
            "y = held ? 1 : 2;"]),
            ["boolean held = holdsAt(cell, box, step);", "x = f(a, 3);", "y = held ? 1 : 2;"])

    def test_only_a_false_condition_is_taken_out(self):
        for condition in ("!planClock", "planClock || box", 'step.has("at")', "!special",
                          'condition.has("holds")', "reach >= 0", "planEntitiesToo"):
            with self.subTest(condition=condition):
                lines = [f"if ({condition}) {{", "a();", "}"]
                self.assertEqual(_unplanned(lines), lines)
        for condition in ("planClock && !myTurn()", "(explosive)", "planEntities || explosive",
                          'box && step.get("x").getAsJsonObject().has("entities")', "reach > 0"):
            with self.subTest(condition=condition):
                self.assertEqual(_unplanned([f"if ({condition}) {{", "a();", "}"]), [])

    def test_a_dropped_guard_leaves_its_statements(self):
        """``call()``'s fuse scans with their ``if (explosive)`` gone: the
        normal form holds them, so the pin below fails."""
        body = _statements(_one(COPIES, "void call(long tick) {"))
        start = body.index("if (explosive) {")
        unguarded = body[:start] + [body[start + 1]] + body[start + 3:]
        self.assertIn("fuseGuard(true);", _unplanned(unguarded))
        self.assertNotIn("fuseGuard(true);", _unplanned(body))


class UnplannedNormalFormTests(unittest.TestCase):
    """Rule 2 over the methods every committed case runs and S2 changes --
    the call, the step switch, the waits and what they read of a container,
    ``still``, ``record`` and ``random_tick`` with the growth it starts --
    each as its normal form: what an input naming no plan field and no new
    field runs. Against the pristine driver, each is its statements but for
    what H1 left unguarded on purpose: in ``call()``, ``stampClock()``
    (whose first statement returns without ``clock``, pinned above); in the
    switch, the snapshot held in a local, the ``record`` and ``sample`` arms
    routed by ``extraRecord`` and ``has()``, and the arms of ops no committed
    case names; in the waits, ``special``, ``fromStep`` and the ``origin``
    each copy's window counts from, which is its ``since`` here,
    ``windowDetail`` (which returns at once without ``window``, pinned above)
    and, in ``watch``, the loop over its two conditions, left empty. What S2
    adds under a guard leaves each as it stands, whatever it adds; a
    statement added outside one, a guard dropped or loosened, or a pristine
    statement changed changes one, and that change is made here, on purpose,
    with its reason. A new guard written in other words than ``_false``
    reads is named in its test's ``extra``, saying why no committed input
    makes it true."""

    def form(self, source: str, signature: str, extra=()) -> list:
        return _unplanned(_statements(_one(source, signature)), extra)

    def test_call(self):
        signature = "void call(long tick) {"
        self.assertEqual(self.form(COPIES, signature), [
            "if (!placed) {",
            "waiting.removeIf(chunk -> ready(level, chunk));",
            "double seconds = seconds();",
            'awaited.addProperty("ticks", tick);',
            'awaited.addProperty("seconds", seconds);',
            "if (waiting.isEmpty()) {",
            "place();",
            "placed = true;",
            "placedTime = level.getGameTime();",
            "advance(0);",
            "} else if (seconds > awaitSeconds) {",
            "long first = waiting.get(0);",
            'awaited.addProperty("waiting", waiting.size());',
            'fault("await: " + waiting.size() + " of " + chunks.size() + " chunks not ready after " '
            '+ seconds + " s, the first (" + ChunkPos.getX(first) + ", " + ChunkPos.getZ(first) + ")");',
            "finish();",
            "}",
            "return;",
            "}",
            "long now = level.getGameTime() - placedTime;",
            "guard(now);",
            "endPulses(now);",
            "Growth.due(level, growths, now);",
            "sampleDue(now);",
            "advance(now);",
            "stampClock();",
        ])

    def test_perform(self):
        signature = "Hold perform(JsonObject step, long now) {"
        self.assertEqual(self.form(COPIES, signature), [
            'String op = step.get("op").getAsString();',
            "switch (op) {",
            'case "snapshot" -> {',
            'String name = step.get("name").getAsString();',
            "for (Copy copy : copies) {",
            "JsonObject snapshot = copy.snapshot(now);",
            "copy.snapshots.add(name, snapshot);",
            "}",
            "}",
            'case "wake" -> {',
            "return wake(step, now);",
            "}",
            'case "record" -> {',
            "if (extraRecord(step)) {",
            "recordExtra(step, now);",
            "} else {",
            "record(step, now);",
            "}",
            "}",
            'case "wait_until" -> {',
            "return waitUntil(step, now);",
            "}",
            'case "watch" -> {',
            "return watch(step, now);",
            "}",
            'case "use" -> use(step, now, false);',
            'case "press" -> use(step, now, true);',
            'case "pulse" -> pulse(step, now);',
            'case "drop" -> drop(step, now);',
            'case "put" -> put(step, now);',
            'case "loose" -> loose(step, now);',
            'case "still" -> {',
            "return still(step, now);",
            "}",
            'case "time" -> time(step, now);',
            'case "wait" -> {',
            'long until = now + step.get("ticks").getAsLong();',
            "return tick -> tick >= until;",
            "}",
            'case "sample" -> {',
            "sample(step, now);",
            "}",
            'case "random_tick" -> randomTick(step, now);',
            'case "count" -> count(step, now);',
            'case "discard" -> discard(step, now);',
            'case "spawn" -> spawn(step, now);',
            'case "player" -> player(step, now);',
            'case "hurt" -> hurt(step, now);',
            'case "use_item" -> useItem(step, now);',
            'case "ride" -> ride(step, now);',
            'case "effect" -> effect(step, now);',
            'case "raid" -> raid(step, now);',
            'case "place" -> placeBlock(step, now);',
            'case "biome" -> fillBiome(step, now);',
            'case "structure" -> addStructure(step, now);',
            'default -> throw new IllegalStateException("op " + op);',
            "}",
            "return null;",
        ])

    def test_wait_until(self):
        signature = "Hold waitUntil(JsonObject step, long now) {"
        self.assertEqual(self.form(COPIES, signature), [
            'int timeout = step.get("timeout").getAsInt();',
            'boolean box = step.has("from");',
            'boolean special = step.has("entities") || step.has("clock");',
            "boolean fromStep = windowFromStep(step, special);",
            "int count = copies.size();",
            "BlockPos[] cells = new BlockPos[count];",
            "AABB[] boxes = new AABB[count];",
            "long[] since = new long[count];",
            "long[] origin = new long[count];",
            "boolean[] done = new boolean[count];",
            "JsonObject[] events = new JsonObject[count];",
            "for (int i = 0; i < count; i++) {",
            "Copy copy = copies.get(i);",
            "since[i] = copy.lastStimulus;",
            "origin[i] = since[i];",
            'JsonObject event = event(now, "wait_until");',
            "label(event, step);",
            "if (box) {",
            "boxes[i] = copy.box(step);",
            'event.add("from", step.get("from"));',
            'event.add("to", step.get("to"));',
            "} else {",
            'cells[i] = copy.world(step.get("at"));',
            'event.add("at", step.get("at"));',
            "}",
            'event.addProperty("since", since[i]);',
            "windowDetail(event, step, fromStep, origin[i], timeout);",
            "copy.events.add(event);",
            "events[i] = event;",
            "}",
            "Hold check = tick -> {",
            "boolean all = true;",
            "for (int i = 0; i < count; i++) {",
            "if (done[i]) {",
            "continue;",
            "}",
            "boolean held = holdsAt(cells[i], boxes[i], step);",
            "if (held || tick >= origin[i] + timeout) {",
            "done[i] = true;",
            'events[i].add("satisfied", held ? new JsonPrimitive(tick) : JsonNull.INSTANCE);',
            "observe(cells[i], boxes[i], step, events[i]);",
            "} else {",
            "all = false;",
            "}",
            "}",
            "return all;",
            "};",
            "return check.done(now) ? null : check;",
        ])

    def test_watch(self):
        """``firstAt[i]`` and ``thenAt[i]`` are null only where their condition is ``special``, which the fold
        takes out."""
        extra = ("firstAt[i] == null", "thenAt[i] == null")
        signature = "Hold watch(JsonObject step, long now) {"
        self.assertEqual(self.form(COPIES, signature, extra), [
            'JsonObject first = step.getAsJsonObject("first");',
            'JsonObject then = step.getAsJsonObject("then");',
            'int timeout = step.get("timeout").getAsInt();',
            "boolean fromStep = windowFromStep(step, special(first) || special(then));",
            "int count = copies.size();",
            "BlockPos[] firstAt = new BlockPos[count];",
            "BlockPos[] thenAt = new BlockPos[count];",
            "long[] since = new long[count];",
            "long[] origin = new long[count];",
            "long[] seenFirst = new long[count];",
            "long[] seenThen = new long[count];",
            "boolean[] done = new boolean[count];",
            "JsonObject[] events = new JsonObject[count];",
            "Arrays.fill(seenFirst, -1);",
            "Arrays.fill(seenThen, -1);",
            "for (int i = 0; i < count; i++) {",
            "Copy copy = copies.get(i);",
            'firstAt[i] = copy.world(first.get("at"));',
            'thenAt[i] = copy.world(then.get("at"));',
            "since[i] = copy.lastStimulus;",
            "origin[i] = since[i];",
            'JsonObject event = event(now, "watch");',
            "label(event, step);",
            'event.addProperty("since", since[i]);',
            "windowDetail(event, step, fromStep, origin[i], timeout);",
            "for (JsonObject asked : new JsonObject[] {first, then}) {",
            "}",
            "copy.events.add(event);",
            "events[i] = event;",
            "}",
            "Hold check = tick -> {",
            "boolean all = true;",
            "for (int i = 0; i < count; i++) {",
            "if (done[i]) {",
            "continue;",
            "}",
            "if (seenFirst[i] < 0 && (holds(level.getBlockState(firstAt[i]), first))) {",
            "seenFirst[i] = tick;",
            "}",
            "if (seenThen[i] < 0 && (holds(level.getBlockState(thenAt[i]), then))) {",
            "seenThen[i] = tick;",
            "}",
            "if (seenFirst[i] >= 0 && seenThen[i] >= 0 || tick >= origin[i] + timeout) {",
            "done[i] = true;",
            'events[i].add("first", seenFirst[i] < 0 ? JsonNull.INSTANCE : new JsonPrimitive(seenFirst[i]));',
            'events[i].add("then", seenThen[i] < 0 ? JsonNull.INSTANCE : new JsonPrimitive(seenThen[i]));',
            "} else {",
            "all = false;",
            "}",
            "}",
            "return all;",
            "};",
            "return check.done(now) ? null : check;",
        ])

    def test_holds_at(self):
        signature = "boolean holdsAt(BlockPos cell, AABB box, JsonObject condition) {"
        self.assertEqual(self.form(COPIES, signature), [
            "if (box != null) {",
            'return Contents.matches(Contents.loose(level, box), condition.getAsJsonObject("loose"));',
            "}",
            "if (!holds(level.getBlockState(cell), condition)) {",
            "return false;",
            "}",
            'if (!condition.has("holds")) {',
            "return true;",
            "}",
            "TreeMap<String, Integer> items = Contents.items(level.getBlockEntity(cell));",
            'return items != null && Contents.matches(items, condition.getAsJsonObject("holds"));',
        ])

    def test_observe(self):
        signature = "void observe(BlockPos cell, AABB box, JsonObject condition, JsonObject event) {"
        self.assertEqual(self.form(COPIES, signature), [
            "if (box != null) {",
            'event.add("loose", Contents.json(Contents.loose(level, box)));',
            "return;",
            "}",
            'event.addProperty("state", text(level.getBlockState(cell)));',
            'if (condition.has("holds")) {',
            "TreeMap<String, Integer> items = Contents.items(level.getBlockEntity(cell));",
            "if (items != null) {",
            'event.add("items", Contents.json(items));',
            "}",
            "}",
        ])

    def test_still(self):
        signature = "Hold still(JsonObject step, long now) {"
        self.assertEqual(self.form(COPIES, signature), [
            'int timeout = step.get("timeout").getAsInt();',
            "int count = copies.size();",
            "long[] since = new long[count];",
            "long[] quietAt = new long[count];",
            "boolean[] done = new boolean[count];",
            "JsonObject[] events = new JsonObject[count];",
            "Arrays.fill(quietAt, -1);",
            "for (int i = 0; i < count; i++) {",
            "Copy copy = copies.get(i);",
            "since[i] = copy.lastStimulus;",
            'JsonObject event = event(now, "still");',
            "label(event, step);",
            'event.addProperty("since", since[i]);',
            "copy.events.add(event);",
            "events[i] = event;",
            "}",
            "Hold check = tick -> {",
            "boolean all = true;",
            "for (int i = 0; i < count; i++) {",
            "if (done[i]) {",
            "continue;",
            "}",
            "Copy copy = copies.get(i);",
            "int moving = copy.moving();",
            "int pending = copy.pending();",
            "boolean quiet = moving == 0 && pending == 0;",
            "long last = since[i] + timeout;",
            "JsonElement satisfied = null;",
            "if (quiet && quietAt[i] >= 0 && quietAt[i] <= last) {",
            "satisfied = new JsonPrimitive(quietAt[i]);",
            "} else if (tick > last) {",
            "satisfied = JsonNull.INSTANCE;",
            "}",
            "quietAt[i] = quiet ? tick : -1;",
            "if (satisfied != null) {",
            "done[i] = true;",
            'events[i].add("satisfied", satisfied);',
            'events[i].addProperty("moving", moving);',
            'events[i].addProperty("pending", pending);',
            "} else {",
            "all = false;",
            "}",
            "}",
            "return all;",
            "};",
            "return check.done(now) ? null : check;",
        ])

    def test_record(self):
        signature = "void record(JsonObject step, long now) {"
        self.assertEqual(self.form(COPIES, signature), [
            "for (Copy copy : copies) {",
            'BlockPos pos = copy.world(step.get("at"));',
            'JsonObject event = event(now, "record");',
            "label(event, step);",
            'event.add("at", step.get("at"));',
            'event.addProperty("state", text(level.getBlockState(pos)));',
            "String entity = copy.blockEntity(pos);",
            "if (entity != null) {",
            'event.addProperty("be", entity);',
            "}",
            "TreeMap<String, Integer> items = Contents.items(level.getBlockEntity(pos));",
            "if (items != null) {",
            'event.add("items", Contents.json(items));',
            "}",
            "copy.events.add(event);",
            "}",
        ])

    def test_random_tick(self):
        """Every committed ``until`` names ``at`` and ``block`` alone, since
        protocol 2's check refused any other key until H1, so
        ``asked.has("props")`` (S2, D14) is false."""
        signature = "void randomTick(JsonObject step, long now) {"
        self.assertEqual(self.form(COPIES, signature, ('asked.has("props")',)), [
            'long ticks = step.get("ticks").getAsLong();',
            'JsonObject asked = step.has("until") ? step.getAsJsonObject("until") : null;',
            "for (Copy copy : copies) {",
            'BlockPos until = asked == null ? null : copy.world(asked.get("at"));',
            'String block = asked == null ? null : asked.get("block").getAsString();',
            'growths.add(new Growth(Growth.box(copy.world(step.get("from")), copy.world(step.get("to"))), now + '
            "ticks, until, block));",
            'JsonObject event = event(now, "random_tick");',
            "label(event, step);",
            'event.add("from", step.get("from"));',
            'event.add("to", step.get("to"));',
            'event.addProperty("ticks", ticks);',
            "if (asked != null) {",
            'event.add("until", asked);',
            "}",
            "copy.events.add(event);",
            "copy.lastStimulus = now;",
            "}",
        ])

    def test_growth_tick(self):
        """``withProps`` is null for every growth a committed case starts:
        set only from an ``until`` naming ``props`` (S2, D14), which no
        committed one names (see ``test_random_tick``)."""
        signature = "boolean tick(ServerLevel level, long now) {"
        self.assertEqual(self.form(TEXT, signature, ("withProps != null",)), [
            "if (end <= now) {",
            "return true;",
            "}",
            "for (BlockPos pos : cells) {",
            "BlockState state = level.getBlockState(pos);",
            "if (state.isRandomlyTicking()) {",
            "state.randomTick(level, pos, level.getRandom());",
            "}",
            "}",
            "return until != null",
            "&& BuiltInRegistries.BLOCK.getKey(level.getBlockState(until).getBlock()).toString().equals(block);",
        ])

    def test_contents_matches(self):
        """Every committed ``holds`` and ``loose`` names a ``count`` (``asked``
        refused one without it before H1), so ``!asked.has("count")`` is false."""
        extra = ('!asked.has("count")',)
        signature = "static boolean matches(Map<String, Integer> totals, JsonObject asked) {"
        self.assertEqual(self.form(TEXT, signature, extra), [
            'JsonElement item = asked.get("item");',
            "int total = 0;",
            "if (item == null || item.isJsonNull()) {",
            "for (int count : totals.values()) {",
            "total += count;",
            "}",
            "} else {",
            "total = totals.getOrDefault(item.getAsString(), 0);",
            "}",
            'return total == asked.get("count").getAsInt();',
        ])

    def test_asked(self):
        """As for ``matches``: every committed ``holds`` and ``loose`` names a ``count``."""
        extra = ('!asked.has("count")',)
        signature = "static void asked(JsonElement element, String what) {"
        self.assertEqual(self.form(TEXT, signature, extra), [
            "JsonObject asked = object(element, what);",
            'JsonElement item = asked.get("item");',
            "if (item != null && !item.isJsonNull()) {",
            "item(item, what);",
            "}",
            'integer(asked.get("count"), what + " count", 0, 100000);',
        ])


if __name__ == "__main__":
    unittest.main()
