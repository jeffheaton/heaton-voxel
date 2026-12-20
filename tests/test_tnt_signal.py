"""The TNT in the static signal model, and the sweep that holds it to the
game.

``TntBlock`` (javap, 26.4): ``onPlace`` and ``neighborChanged`` each ask
``hasNeighborSignal`` of the block's cell and, where it is true and
``prime`` answers true -- the world's ``tnt_explodes`` on, as by default,
and only on a ``ServerLevel`` -- remove the block, a primed entity in its
place; it declares no ``updateShape``. So a TNT is at rest where no
neighbor signal reaches it, and where one does its next update takes it
away: a fault named ``"primed"``, the entity never followed. It reads a
signal and is no family: the model judges it in a table of its own,
``redstone.CHARGE_RESTS``, so ``FAMILIES`` stays fifteen.

``tnt_update`` (``tools/probe_redstone.py``) asks the game's grid of 4,096
cases, a TNT at the center of a ball of radius 2, its six shape updates and
``hasNeighborSignal`` everywhere and its neighbor update only where the
model reads it at rest, through questions ``RedstoneProbe.java`` already
answers. Nothing here starts a JVM; a run stands the model in for the game.
"""

import os
import shutil
import tempfile
import unittest
from types import MappingProxyType
from unittest import mock

from fixtures import redstone_cases
from fixtures.redstone_cases import answer
from heaton_voxel.blocks import BlockState
from heaton_voxel.craft import redstone
from heaton_voxel.craft._plan import PlanView
from heaton_voxel.craft.block_facts import (
    GAME_VERSION,
    classes_of,
    family_of,
)
from heaton_voxel.craft.block_registry import BLOCK_IDS
from heaton_voxel.craft.redstone import (
    ARM_RESTS,
    BULB_RESTS,
    CHARGE_RESTS,
    CONTAINER_RESTS,
    FAMILIES,
    LECTERN_RESTS,
    SENSOR_RESTS,
    RestFault,
    Unjudged,
    Update,
    next_update,
    rest_state,
    settle,
)
from tests import test_probe_redstone as base

probe = base.probe

O = (0, 0, 0)
TNT = "minecraft:tnt[unstable=false]"
UNSTABLE = "minecraft:tnt[unstable=true]"
STONE = "minecraft:stone"
REDSTONE_BLOCK = "minecraft:redstone_block"

#: What a primed TNT's fault says, word for word.
PRIMED = ("is primed at its next neighbor update: a neighbor signal reaches it, so "
          "the game takes the block away, a primed TNT in its place "
          "(TntBlock.neighborChanged and prime, where the world's tnt_explodes is "
          "on), which nothing here follows")

#: Neighborhoods of a TNT at the origin: what stands round it, and whether a
#: neighbor signal reaches it (``hasNeighborSignal`` of its own cell alone:
#: no quasi reach, unlike a piston's).
POSES = {
    "nothing": ({}, False),
    "a block of redstone beside it": ({(1, 0, 0): REDSTONE_BLOCK}, True),
    "a block of redstone two above it": ({(0, 2, 0): REDSTONE_BLOCK}, False),
    "a block of redstone across a diagonal": ({(1, 1, 0): REDSTONE_BLOCK}, False),
    "a lever on it, on": (
        {(1, 0, 0): "minecraft:lever[face=wall,facing=east,powered=true]"}, True),
    "a lever on it, off": (
        {(1, 0, 0): "minecraft:lever[face=wall,facing=east,powered=false]"}, False),
    "a lit torch under it": ({(0, -1, 0): "minecraft:redstone_torch[lit=true]"}, True),
    "a lit torch on it": ({(0, 1, 0): "minecraft:redstone_torch[lit=true]"}, False),
    "a powered repeater facing into it": (
        {(1, 0, 0): "minecraft:repeater[delay=1,facing=east,locked=false,powered=true]"},
        True),
    "a powered repeater facing away": (
        {(1, 0, 0): "minecraft:repeater[delay=1,facing=west,locked=false,powered=true]"},
        False),
    "stone a repeater powers beside it": (
        {(1, 0, 0): STONE,
         (2, 0, 0): "minecraft:repeater[delay=1,facing=east,locked=false,powered=true]"},
        True),
    "dust on it": (
        {(0, 1, 0): "minecraft:redstone_wire[east=none,north=none,power=15,south=none,"
                    "west=none]"}, True),
}


def view_of(cells, center=TNT, **kwargs) -> PlanView:
    return PlanView.of({O: center, **cells}, **kwargs)


class TableTests(unittest.TestCase):
    """``CHARGE_RESTS``: a table of its own, beside the sensors', its one
    class the TNT's own and a signal reader, no family; ``FAMILIES``
    fifteen as every pin holds it; no class or word in two tables."""

    def test_a_table_of_its_own_and_the_families_still_fifteen(self):
        self.assertEqual(dict(CHARGE_RESTS), {"TntBlock": "tnt"})
        self.assertIsInstance(CHARGE_RESTS, MappingProxyType)
        with self.assertRaises(TypeError):
            CHARGE_RESTS["TntBlock"] = "dust"
        found = sorted(name for name in BLOCK_IDS
                       if classes_of(name) and classes_of(name)[0] in CHARGE_RESTS)
        self.assertEqual(found, ["minecraft:tnt"])
        self.assertEqual(family_of("minecraft:tnt"), "TntBlock")
        self.assertNotIn("TntBlock", FAMILIES)
        self.assertEqual(len(FAMILIES), 15)
        self.assertEqual(list(FAMILIES)[-2:], ["PoweredRailBlock", "RailBlock"])
        tables = (FAMILIES, CONTAINER_RESTS, ARM_RESTS, SENSOR_RESTS, LECTERN_RESTS,
                  BULB_RESTS, CHARGE_RESTS)
        classes = [key for table in tables for key in table]
        words = [word for table in tables for word in set(table.values())]
        self.assertEqual(len(classes), len(set(classes)))
        self.assertEqual(len(words), len(set(words)))
        for name in ("CHARGE_RESTS", "has_neighbor_signal"):
            self.assertIn(name, redstone.__all__)

    def test_it_is_judged_counted_and_named_in_the_words_of_the_rest(self):
        state = BlockState.parse(TNT)
        self.assertEqual(redstone._kind_of(state), "tnt")
        self.assertEqual(redstone._kind_of(BlockState.parse(UNSTABLE)), "tnt")
        self.assertIn("tnt", redstone._NEXT)
        self.assertIn("a waxed copper bulb, a TNT, a note block, a powered",
                      redstone._JUDGED_WORDS)
        counted = [family for family, _one, _many in redstone._COUNTED]
        self.assertEqual(counted[-3:], ["tnt", "observer", "daylight detector"])
        self.assertIn(("tnt", "TNT", "TNTs"), redstone._COUNTED)
        self.assertIn("CHARGE_RESTS", redstone.__doc__)


class HasNeighborSignalTests(unittest.TestCase):
    """``has_neighbor_signal`` is ``SignalGetter.hasNeighborSignal`` under
    its own name: the port :func:`powered` is, for every cell."""

    def test_it_is_powered_under_its_own_name(self):
        for what, (cells, signal) in POSES.items():
            with self.subTest(what=what):
                view = view_of(cells)
                self.assertIs(redstone.has_neighbor_signal(view, O), signal)
                self.assertEqual(redstone.has_neighbor_signal(view, O),
                                 redstone.powered(view, O))
                for cell in cells:
                    self.assertEqual(redstone.has_neighbor_signal(view, cell),
                                     redstone.powered(view, cell))

    def test_a_neighbor_not_read_is_an_unknown_and_a_cell_refused(self):
        view = PlanView.of({O: TNT}, elsewhere=None)
        found = redstone.has_neighbor_signal(view, O)
        self.assertIsInstance(found, redstone.Unknown)
        with self.assertRaises(Exception):
            redstone.has_neighbor_signal(view, "nowhere")


class RestTests(unittest.TestCase):
    """At rest where no neighbor signal reaches it; primed where one does,
    its neighbor update a removal and a fault named ``"primed"``, by the
    neighbor update and at once; its ``unstable`` changes nothing; no
    shape update changes it; an unread neighbor leaves it not judged."""

    def test_every_pose_rests_or_is_primed_by_the_signal_alone(self):
        for center in (TNT, UNSTABLE):
            for what, (cells, signal) in POSES.items():
                with self.subTest(center=center, what=what):
                    found = next_update(view_of(cells, center), O)
                    self.assertIsInstance(found, Update)
                    self.assertEqual(found.shape, ())
                    self.assertEqual(found.watch, ())
                    if signal:
                        self.assertFalse(found.at_rest)
                        self.assertEqual(found.neighbor, ("remove",))
                        self.assertIsNone(found.after)
                        self.assertEqual(found.note, ("primed", O, PRIMED))
                    else:
                        self.assertTrue(found.at_rest)
                        self.assertEqual((found.neighbor, found.note), ((), ()))
                        self.assertEqual(found.after, found.stored)

    def test_a_rest_report_names_a_primed_tnt_and_counts_every_tnt(self):
        cells = {**POSES["a block of redstone beside it"][0], (0, -1, 0): STONE}
        report = rest_state(view_of(cells))
        self.assertEqual(report.faults, (RestFault(
            O, BlockState.parse(TNT), "primed", (), None, "neighbor", 0, PRIMED),))
        self.assertEqual(report.judged, 1)
        text = report.text().splitlines()
        self.assertEqual(text[0], "read 3 cells: 1 TNT; 2 others")
        self.assertIn(f"  (0, 0, 0) {TNT}: {PRIMED}", text)
        quiet = rest_state(view_of({(3, 0, 0): TNT, (0, -1, 0): STONE}))
        self.assertEqual((quiet.faults, quiet.unjudged, quiet.judged), ((), (), 2))
        self.assertEqual(quiet.text().splitlines()[0], "read 3 cells: 2 TNTs; 1 other")
        declared = rest_state(view_of(cells), intended=[O])
        self.assertEqual(declared.faults, ())
        self.assertEqual([fault.kind for fault in declared.intended], ["primed"])

    def test_fire_or_lava_beside_it_is_no_signal_and_the_words_say_so(self):
        """A signal is all the rule reads. Fire beside a TNT primes it at its
        burn check (``FireBlock.checkBurnOut`` 99-119 calls
        ``TntBlock.prime``, javap 26.4), lava by the fire it sets, and an
        explosion or a burning projectile too, none of them a signal: the
        model reads such a TNT at rest, and its words say that is not
        judged here but by the writer's surroundings check."""
        for what, beside in (("fire", "minecraft:fire[age=0,east=false,north=false,"
                                       "south=false,up=false,west=false]"),
                             ("lava", "minecraft:lava[level=0]")):
            with self.subTest(beside=what):
                view = view_of({(1, 0, 0): beside, (0, -1, 0): STONE})
                self.assertTrue(next_update(view, O).at_rest)
                report = rest_state(view, [O])
                self.assertEqual((report.faults, report.unjudged), ((), ()))
        comment = " ".join(redstone._next_tnt.__doc__.split())
        self.assertIn("FireBlock.checkBurnOut", comment)
        self.assertIn("a TNT beside fire or lava reads at rest", comment)
        module = " ".join(redstone.__doc__.split())
        self.assertIn("so fire beside it, an explosion or a burning projectile, "
                      "which prime it too, are no part of its rest", module)

    def test_an_unread_neighbor_leaves_it_not_judged(self):
        view = PlanView.of({O: TNT}, elsewhere=None)
        found = next_update(view, O)
        self.assertIsInstance(found, Unjudged)
        self.assertIn("is not in the plan", found.reason)
        report = rest_state(view, [O])
        self.assertEqual([each.cell for each in report.unjudged], [O])
        self.assertEqual(report.faults, ())

    def test_the_tokens_the_sweep_compares(self):
        """What the model answers the three questions the sweep asks: a
        shape update ``same`` from every side, ``has`` the signal, and the
        neighbor update ``none`` where it rests -- the one pose the sweep
        asks it of -- and ``remove`` where it is primed."""
        for what, (cells, signal) in POSES.items():
            with self.subTest(what=what):
                view = view_of(cells)
                for side in redstone.SIDES:
                    self.assertEqual(answer(view, f"shape:{side}", O), "same")
                self.assertEqual(answer(view, "has", O), "1" if signal else "0")
                self.assertEqual(answer(view, "neighbor", O),
                                 "remove" if signal else "none")


class SettleTests(unittest.TestCase):
    """A TNT among a settle's cells is held as it stands and named, since a
    signal that reaches it as the circuit settles primes it: never a phase
    of its own any more, and never a family the settle follows."""

    def test_a_tnt_is_named_at_rest_and_primed(self):
        found = settle(view_of({}), [O])
        self.assertEqual(len(found.unjudged), 1)
        self.assertEqual(found.unjudged[0].reason,
                         "a TNT is primed wherever a signal reaches it as the circuit "
                         "settles, and what it does then is play, which settling "
                         "does not follow")
        primed = settle(view_of(POSES["a block of redstone beside it"][0]), [O])
        self.assertEqual(primed.unjudged[0].reason,
                         "a neighbor signal reaches it as it stands, so its next "
                         "neighbor update primes it (TntBlock.neighborChanged and "
                         "prime, where the world's tnt_explodes is on), and what it "
                         "does then is play, which settling does not follow")
        self.assertEqual(primed.unjudged[0].reason.count("follow"), 1)
        for each in (found, primed):
            self.assertNotIn("phase", each.unjudged[0].reason)
            self.assertEqual(each.changed, ())

    def test_a_line_that_reaches_it_still_settles(self):
        lever = (-2, 0, 0)
        cells = {lever: "minecraft:lever[face=floor,facing=east,powered=false]",
                 (-1, 0, 0): "minecraft:repeater[delay=1,facing=west,locked=false,"
                             "powered=false]",
                 (-2, -1, 0): STONE, (-1, -1, 0): STONE, (0, -1, 0): STONE}
        view = view_of(cells)
        thrown = settle(view, list(cells) + [O], forced={
            lever: BlockState.parse("minecraft:lever[face=floor,facing=east,"
                                    "powered=true]")})
        self.assertEqual(thrown.states[(-1, 0, 0)].properties["powered"], "true")
        self.assertEqual([each.cell for each in thrown.unjudged], [O])


# --------------------------------------------------------------------------
# The sweep
# --------------------------------------------------------------------------


#: The sweep, last of the twenty-three: ``NEW_SWEEPS`` names it until the
#: run that vendors it, and is emptied after.
TNT_SWEEPS = ("tnt_update",)


def _counts(n: int) -> dict:
    return {**base.GATE_COUNTS, "tnt_update": n}


class SweepTests(unittest.TestCase):
    """``tnt_update``: its number, count and cap; its place last among the
    sweeps and in ``NEW_SWEEPS`` until vendored; each case a TNT at the
    center of a ball, a neighborhood's two cases its two ``unstable``;
    the neighbor update asked exactly where the model reads it at rest;
    the counts over the whole sweep and the line a run prints; a draw that
    is not what it must be refused before the game is asked; a mutation of
    the signal reading caught; its table written out; its premises; and
    the Java untouched, the sweep asking only what it answers."""

    @classmethod
    def setUpClass(cls):
        cls.pools = probe.make_pools()

    def test_the_sweep_is_numbered_counted_capped_and_last(self):
        self.assertEqual(probe.SWEEP_IDS["tnt_update"], 21)
        self.assertEqual(sorted(probe.SWEEP_IDS.values(), key=lambda n: n or 0)[-1], 21)
        self.assertEqual(probe.COUNTS["tnt_update"], 4096)
        self.assertEqual(probe.CAPS["tnt_update"], 64)
        self.assertEqual(redstone_cases.SWEEPS[-1:], TNT_SWEEPS)
        self.assertEqual(len(redstone_cases.SWEEPS), 23)
        self.assertNotIn("tnt_update", redstone_cases.SETTLE_SWEEPS)
        self.assertNotIn("tnt_update", redstone_cases.HAND_SWEEPS)
        self.assertIn(redstone_cases.NEW_SWEEPS, (TNT_SWEEPS, ()))
        self.assertIs(probe.NEW_SWEEPS, redstone_cases.NEW_SWEEPS)
        self.assertIs(probe.HELD_SWEEPS, probe.SWEEPS)

    def test_expected_sweeps_holds_both_states_of_new_sweeps(self):
        """With ``NEW_SWEEPS`` naming the sweep, a fixture without it and
        one with it are both what is expected; emptied, only the one with
        it. The committed fixture is one of the two."""
        sweeps = redstone_cases.SWEEPS
        without = sweeps[:-1]
        for new in (TNT_SWEEPS, ()):
            with self.subTest(new=new), \
                    mock.patch.object(redstone_cases, "NEW_SWEEPS", new):
                expected = redstone_cases.expected_sweeps
                self.assertEqual(expected(sweeps), sweeps)
                self.assertEqual(expected(without), without if new else sweeps)
        held = tuple(base._vendored().sweeps)
        self.assertIn(held, (without, sweeps))
        self.assertEqual(held, redstone_cases.expected_sweeps(held))

    def test_a_case_is_made_the_same_twice_and_neighborhoods_pair(self):
        for index in (0, 7, 131, 4095):
            base.assert_same_case(self, probe.case("tnt_update", index, self.pools),
                                  probe.case("tnt_update", index, self.pools),
                                  f"tnt_update {index}")
        for neighborhood in (0, 5, 117):
            stable, unstable = (probe.case("tnt_update", 2 * neighborhood + pose,
                                           self.pools) for pose in (0, 1))
            self.assertEqual(stable.cells[O], BlockState.parse(TNT))
            self.assertEqual(unstable.cells[O], BlockState.parse(UNSTABLE))
            self.assertEqual({c: s for c, s in stable.cells.items() if c != O},
                             {c: s for c, s in unstable.cells.items() if c != O})
            self.assertEqual(stable.asks, unstable.asks)
        self.assertNotEqual(probe.case("tnt_update", 1, self.pools).cells,
                            probe.case("tnt_update", 2, self.pools).cells)
        self.assertNotEqual(probe.case("tnt_update", 0, self.pools).cells,
                            probe.case("note_update", 0, self.pools).cells)

    def test_each_case_asks_its_shapes_and_has_and_its_neighbor_only_at_rest(self):
        for made in base._first_cases("tnt_update", 400):
            self.assertEqual(made.asks[:7], (*(f"shape:{side}" for side in probe.SIDES),
                                             "has"), made.index)
            rests = probe._tnt_rests(made.cells, made.tiles)
            self.assertIsNotNone(rests, made.index)
            self.assertEqual(made.asks[7:], ("neighbor",) if rests else (), made.index)
            view = PlanView.of(made.cells, block_entities=made.tiles)
            if rests:
                self.assertTrue(answer(view, "neighbor", O).startswith("none"),
                                made.index)
            self.assertEqual(rests, not redstone.powered(view, O), made.index)

    def test_the_kinds_asked_are_ones_the_java_already_answers(self):
        """``RedstoneProbe.java`` is not edited for this sweep: every kind
        it asks is a case the Java has, and the probe's text is the file."""
        kinds = probe.asked_kinds(base._first_cases("tnt_update", 400))
        self.assertEqual(kinds, {"shape", "has", "neighbor"})
        for kind in kinds:
            self.assertIn(f'case "{kind}":', probe.PROBE)
        with open(probe.PROBE_JAVA, encoding="utf-8", newline="") as handle:
            self.assertEqual(handle.read(), probe.PROBE)
        self.assertNotIn("Tnt", probe.PROBE)

    def test_the_whole_sweep_counts_its_poses_and_draws_what_it_must(self):
        made = base._first_cases("tnt_update", 4096)
        poses = probe.tnt_poses(made)
        self.assertEqual(poses, {"resting": 1388, "primed": 2708, "unknown": 0})
        self.assertEqual(probe.tnt_faults(made), [])
        self.assertEqual(sum("neighbor" in each.asks for each in made), 1388)
        quiet = [each for each in made if (each.index // 2) % 2 == 1]
        self.assertGreater(probe.tnt_poses(quiet)["resting"],
                           probe.tnt_poses(quiet)["primed"])
        self.assertEqual(sum(each.cells[O].properties["unstable"] == "true"
                             for each in made), 2048)
        self.assertGreater(sum(bool(each.tiles) for each in made), 1000)

    def test_the_stratum_reads_the_games_answer(self):
        made = probe.case("tnt_update", 3, self.pools)
        said = base._model_answers(made)
        stratum = probe.stratum(made, said)
        by_token = dict(zip(made.asks, said))
        self.assertEqual(stratum, f"unstable, has {by_token['has']}, quiet")
        self.assertEqual(probe.stratum(probe.case("tnt_update", 0, self.pools),
                                       base._model_answers(
                                           probe.case("tnt_update", 0, self.pools)))
                         .split(",")[0], "stable")

    def test_a_draw_that_is_not_what_it_must_be_is_refused(self):
        made = list(base._first_cases("tnt_update", 16))
        self.assertEqual(probe.tnt_faults(made), [])
        with mock.patch.object(probe, "_tnt_rests", lambda cells, tiles: True):
            loud = [probe.case("tnt_update", index, self.pools) for index in range(16)]
        faults = probe.tnt_faults(loud)
        self.assertTrue(any("its neighbor update is asked, where the model reads it "
                            "primed" in fault for fault in faults), faults)
        quiet = [each._replace(asks=each.asks[:7]) for each in made]
        self.assertTrue(any("left unasked, where the model reads it at rest" in fault
                            for fault in probe.tnt_faults(quiet)))
        self.assertTrue(any("half" in fault for fault in probe.tnt_faults(made[:-1])))
        self.assertTrue(any("fewer than a quarter" in fault
                            for fault in probe.tnt_faults(made[:8])))
        stray = made[0]._replace(cells={**made[0].cells, O: BlockState.parse(STONE)})
        self.assertTrue(any("its center is no TNT" in fault
                            for fault in probe.tnt_faults([stray, *made[1:]])))
        apart = made[1]._replace(cells={**made[1].cells,
                                        (0, 2, 0): BlockState.parse(REDSTONE_BLOCK)})
        self.assertTrue(any("otherwise than tnt_update 0's" in fault
                            for fault in probe.tnt_faults([made[0], apart, *made[2:]])))

    def test_a_rest_rule_that_never_primes_is_refused_before_the_game_is_asked(self):
        made = list(base._first_cases("tnt_update", 16))
        resting = redstone._NEXT["tnt"]

        def never_primes(view, cell, state):
            return redstone.Update(cell, state, (), (), state)

        def always_primes(view, cell, state):
            return redstone.Update(cell, state, (), ("remove",), None,
                                   note=("primed", cell, "primed"))

        with mock.patch.dict(redstone._NEXT, {"tnt": never_primes}):
            faults = probe.tnt_faults(made)
        self.assertTrue(any("does not prime it, where a neighbor signal reaches it"
                            in fault for fault in faults), faults)
        with mock.patch.dict(redstone._NEXT, {"tnt": always_primes}):
            faults = probe.tnt_faults(made)
        self.assertTrue(any("otherwise than at rest, where no neighbor signal"
                            in fault for fault in faults), faults)
        self.assertIs(redstone._NEXT["tnt"], resting)
        self.assertEqual(probe.tnt_faults(made), [])

    def test_a_run_prints_the_counts_and_a_bad_draw_asks_nothing(self):
        scratch = tempfile.mkdtemp(prefix="probe-redstone-tnt-")
        self.addCleanup(shutil.rmtree, scratch, ignore_errors=True)
        target = os.path.join(scratch, "redstone.json")
        counts = _counts(16)
        code, out, _err = base._run(["--version", GAME_VERSION, "--check", "--out",
                                     target], counts=counts, caps=counts)
        self.assertEqual(code, 0, out)
        self.assertFalse(os.path.exists(target))
        poses = probe.tnt_poses(base._first_cases("tnt_update", 16))
        line = probe.TNT_UNASKED.format(cases=16, resting=poses["resting"],
                                        primed=poses["primed"])
        self.assertIn(line + "\n", out)
        self.assertRegex(line, r"\Atnt_update: 16 cases, \d+ asked their neighbor "
                               r"update, where the model reads them at rest; \d+ a "
                               r"neighbor signal reaches, left unasked")
        game = base._Game()
        with mock.patch.object(probe, "_tnt_rests", lambda cells, tiles: True):
            code, _out, err = base._run(["--version", GAME_VERSION, "--out", target],
                                        game=game, counts=counts, caps=counts)
        self.assertEqual(code, 1)
        self.assertIn("the TNT update sweep's draw is not what it must be", err)
        self.assertEqual(game.asked, [])
        self.assertFalse(os.path.exists(target))

    def test_a_mutation_of_the_signal_reading_is_caught(self):
        """A model blind to the signal from its north reads some case of the
        first 64 at rest where the game finds it powered: ``has`` disagrees,
        the run refuses, exit 1, and writes nothing; the honest run over the
        same cases passes."""
        counts = _counts(64)

        def blind(original):
            """``redstone._powered`` with a TNT blind to the signal from its
            north side, every other block read as ``original`` reads it."""
            def powered(view, cell):
                state = view.state(cell)
                if state is None or state.name != "minecraft:tnt":
                    return original(view, cell)
                x, y, z = cell
                return redstone._any_positive(
                    redstone._signal(view, (x + dx, y + dy, z + dz), back, False)
                    for side, (dx, dy, dz), back in redstone._AROUND
                    if side != "north")
            return powered

        made = base._first_cases("tnt_update", 64)
        patch = mock.patch.object(redstone, "_powered", blind(redstone._powered))
        patch.start()
        try:
            moved = [each.index for each in made
                     if probe._tnt_rests(each.cells, each.tiles)
                     != ("neighbor" in each.asks)]
        finally:
            patch.stop()
        self.assertTrue(moved)
        scratch = tempfile.mkdtemp(prefix="probe-redstone-tnt-")
        self.addCleanup(shutil.rmtree, scratch, ignore_errors=True)
        target = os.path.join(scratch, "redstone.json")
        code, out, _err = base._run(["--version", GAME_VERSION, "--check", "--out",
                                     target], game=base._GridGame(), counts=counts,
                                    caps=counts)
        self.assertEqual(code, 0, out)
        patch = mock.patch.object(redstone, "_powered", blind(redstone._powered))
        patch.start()
        try:
            code, out, _err = base._run(["--version", GAME_VERSION, "--out", target],
                                        game=base._GridGame(patch), counts=counts,
                                        caps=counts)
        finally:
            patch.stop()
        self.assertEqual(code, 1, out)
        self.assertIn("answers disagree", out)
        self.assertRegex(out, r"tnt_update \d+")
        self.assertFalse(os.path.exists(target))

    def test_the_table_it_classifies_by_is_written_out(self):
        self.assertEqual(dict(probe.GROUP11_FAMILIES), {"TntBlock": "tnt"})
        self.assertIsNot(probe.GROUP11_FAMILIES, CHARGE_RESTS)
        self.assertEqual(dict(probe.GROUP11_FAMILIES), dict(CHARGE_RESTS))
        with mock.patch.object(redstone, "CHARGE_RESTS",
                               MappingProxyType({"TntBlock": "changed"})):
            self.assertEqual(probe._family_word(BlockState.parse(TNT),
                                                probe.GROUP11_FAMILIES), "tnt")

    def test_its_premises_are_named_last_and_the_unasked_said(self):
        block = "net.minecraft.world.level.block.TntBlock"
        entity = "net.minecraft.world.entity.item.PrimedTnt"
        self.assertEqual(probe.GROUP11_PREMISES, (
            (block, ("onPlace", "neighborChanged", "prime", "wasExploded")),
            (entity, ("tick", "explode"))))
        self.assertEqual(probe.PREMISES[-len(probe.GROUP11_PREMISES):],
                         probe.GROUP11_PREMISES)
        self.assertLessEqual({(block, "onPlace"), (block, "prime"),
                              (block, "wasExploded"), (entity, "tick"),
                              (entity, "explode")}, probe.UNASKED_PREMISES)
        self.assertIn((block, "neighborChanged"), probe.PARTLY_ASKED_PREMISES)
        self.assertNotIn((block, "neighborChanged"), probe.UNASKED_PREMISES)
        self.assertIn("ServerLevel", probe.TNT_UNASKED)
        self.assertIn("bombers", probe.TNT_UNASKED)


if __name__ == "__main__":
    unittest.main()
