"""Unit contracts. All inputs are local and hand-authored."""

import asyncio
import ast
import unittest
from dataclasses import FrozenInstanceError, replace
from pathlib import Path

from heaton_voxel_client.intents import (
    ActionPort, ActionResult, BlockFace, Click, Craft, Dig, Look, Move, Outcome, PlayerIntent, Select, Use,
)
from heaton_voxel_client.model import Availability, BlockObservation, Blueprint, RegistryEntry, WorldView
from heaton_voxel_client.replay import load_course
from heaton_voxel_client.testing import (
    FakeAuth, FakeTransport, ManualClock, Reply, ScriptedActions, SyntheticWorld,
)
from heaton_voxel_client.wire import AuthProvider, Transport

ROOT = Path(__file__).resolve().parents[2]
COURSE = ROOT / "fixtures" / "client" / "course-v1.json"
DIM = "test:course"


class ViewTests(unittest.TestCase):
    def setUp(self):
        self.course = load_course(COURSE)
        self.world: WorldView = self.course.world

    def test_terrain(self):
        for cell, expected in [
            ((-1, 0, 0), "known"), ((4, 0, 0), "unknown"), ((-17, -1, 0), "unknown"),
            ((16, 0, 0), "unloaded"), ((16, 32, 0), "out_of_bounds"),
            ((0, -17, 0), "out_of_bounds"), ((0, -16, 0), "unknown"),
        ]:
            with self.subTest(cell=cell):
                obs = self.world.block(DIM, cell)
                self.assertEqual(obs.availability.value, expected)
                self.assertEqual(obs.state, RegistryEntry("minecraft:air") if expected == "known" else None)
        self.assertEqual(self.world.block("test:elsewhere", (-1, 0, 0)).availability,
                         Availability.UNKNOWN)
        self.assertEqual(self.world.chunk(DIM, -1, 0).sections, (-1, 0))
        self.assertEqual(self.world.chunk(DIM, -2, 0).availability, Availability.UNKNOWN)

    def test_section_coordinates(self):
        section = self.world.section(DIM, -1, -1, 0)
        self.assertEqual(section.availability, Availability.KNOWN)
        self.assertIn(((-2, -1, 0), RegistryEntry("minecraft:stone")), section.cells)
        for coords, kind in [((0, 1, 0), "unknown"), ((1, 0, 0), "unloaded"),
                             ((0, 2, 0), "out_of_bounds")]:
            self.assertEqual(self.world.section(DIM, *coords).availability.value, kind)

    def test_blueprint_is_data(self):
        plan = Blueprint(DIM, ((0, 0, 0), (0, 0, 0)), (), (), ())
        with self.assertRaises(ValueError):
            replace(plan, version=2)
        with self.assertRaises(ValueError):
            PlayerIntent(1, 1, 20, plan)

    def test_course_witnesses(self):
        self.assertEqual(len(self.course.collision_cases), 6)
        self.assertEqual(self.world.block(DIM, (0, 0, 0)).state.key, "minecraft:stone")
        self.assertEqual(self.world.block(DIM, (1, 1, 1)).state.key, "minecraft:stone")
        self.assertEqual(self.world.block(DIM, (3, -1, 0)).state.key, "minecraft:lava")

    def test_snapshot(self):
        obs = self.world.observation
        self.assertEqual(obs.inventory.revision, 4)
        self.assertEqual(obs.inventory.slots[1].item.key, "minecraft:oak_log")
        self.assertIsNone(obs.inventory.slots[0])
        self.assertEqual(self.world.nearby(DIM, obs.player.position, 3.99), ())
        self.assertEqual(self.world.nearby(DIM, obs.player.position, 4)[0].generation, 1)
        with self.assertRaises(ValueError):
            self.world.nearby("test:elsewhere", obs.player.position, 4)
        with self.assertRaises(FrozenInstanceError):
            obs.inventory.revision = 7
        newer = replace(obs, revision=2, inventory=replace(obs.inventory, revision=5))
        self.assertEqual(newer.inventory.revision, 5)
        self.assertEqual(obs.inventory.revision, 4)

    def test_no_contradictory_state(self):
        stone = RegistryEntry("minecraft:stone")
        with self.assertRaises(ValueError):
            BlockObservation(Availability.KNOWN)
        with self.assertRaises(ValueError):
            BlockObservation(Availability.UNKNOWN, stone)
        with self.assertRaises(ValueError):
            RegistryEntry("minecraft:oak_log", (("axis", "x"), ("axis", "y")))
        with self.assertRaises(ValueError):
            SyntheticWorld(self.world.observation, (((16, 0, 0), stone),))


class DoubleTests(unittest.IsolatedAsyncioTestCase):
    async def test_transport_boundaries(self):
        fake = FakeTransport([b"abc", b"d"])
        io: Transport = fake
        with self.assertRaises(ValueError):
            await io.read(0)
        self.assertEqual([await io.read(2) for _ in range(4)], [b"ab", b"c", b"d", b""])
        await io.write(b"ok")
        self.assertEqual(fake.sent, [b"ok"])
        await io.close()
        await io.close()
        with self.assertRaises(ConnectionError):
            await io.write(b"late")

    async def test_session(self):
        auth: AuthProvider = FakeAuth()
        profile = await auth.profile()
        self.assertNotIn(profile.uuid, repr(profile))
        await auth.join("synthetic")
        await auth.close()
        with self.assertRaises(PermissionError):
            await auth.join("synthetic")
        with self.assertRaises(PermissionError):
            await FakeAuth(authorized=False).profile()

    async def test_scripted_outcomes(self):
        clock = ManualClock()
        actions: ActionPort = ScriptedActions(clock, [
            Reply(5, ActionResult(1, Outcome.CONFIRMED, 2)),
            Reply(6, ActionResult(2, Outcome.REFUSED, reason="stale_inventory")),
            Reply(7, ActionResult(3, Outcome.DISCONNECTED)),
            Reply(8, ActionResult(4, Outcome.CONFIRMED, 3)),
        ])
        for key, cmd, result in [
            (1, Move(1, 0), Outcome.CONFIRMED),
            (2, Click(1, 0, 4, 1), Outcome.REFUSED),
            (3, Use(None), Outcome.DISCONNECTED),
            (4, Dig(BlockFace((0, 0, 0), "up")), Outcome.TIMED_OUT),
            (5, Craft(RegistryEntry("minecraft:stick")), Outcome.TIMED_OUT),
        ]:
            outcome = await actions.submit(PlayerIntent(key, 1, 8, cmd))
            self.assertEqual(outcome.outcome, result)
        self.assertEqual(clock.now_ms, 8)

    async def test_cancel_pending_and_reject_reuse(self):
        actions = ScriptedActions(ManualClock(), [Reply(2, ActionResult(1, Outcome.CONFIRMED, 2))])
        intent = PlayerIntent(1, 1, 20, Select(1))
        task = asyncio.create_task(actions.submit(intent))
        await asyncio.sleep(0)
        actions.cancel(1)
        self.assertEqual((await task).outcome, Outcome.CANCELED)
        with self.assertRaises(ValueError):
            await actions.submit(intent)

    def test_malformed_commands(self):
        for make in [lambda: PlayerIntent(1, 2, float("inf"), Move(0, 0)),
                     lambda: PlayerIntent(1, 2, 10, "set_block"),
                     lambda: Click(0, 0, 0, 1, 5), lambda: BlockFace((1,), "right"),
                     lambda: Use(None, "left"), lambda: Select(True),
                     lambda: ActionResult(-1, Outcome.TIMED_OUT)]:
            with self.assertRaises(ValueError):
                make()

    async def test_confirmation_requires_evidence(self):
        with self.assertRaises(ValueError):
            ActionResult(1, Outcome.CONFIRMED)
        actions = ScriptedActions(ManualClock(), [Reply(2, ActionResult(1, Outcome.CONFIRMED, 1))])
        with self.assertRaises(ValueError):
            await actions.submit(PlayerIntent(1, 1, 20, Look(10, -5)))
        with self.assertRaises(ValueError):
            Move(float("nan"), 0)
        with self.assertRaises(ValueError):
            Look(0, -91)
        with self.assertRaises(ValueError):
            Click(1, 0, 2, -1)


class BoundaryTests(unittest.TestCase):
    def test_dependency_direction(self):
        for directory, banned in [
            ("heaton_voxel", ("heaton_voxel_client", "heaton_voxel_remote", "heaton_voxel_agents")),
            ("client/src", ("heaton_voxel.craft", "heaton_voxel.world", "heaton_voxel_remote",
                            "heaton_voxel_agents", "harness", "client.harness")),
        ]:
            for path in (ROOT / directory).rglob("*.py"):
                for node in ast.walk(ast.parse(path.read_bytes())):
                    if isinstance(node, ast.Import):
                        names = [n.name for n in node.names]
                    elif isinstance(node, ast.ImportFrom):
                        module = node.module or ""
                        names = [module, *(module + "." + n.name for n in node.names)]
                    else:
                        continue
                    for name in names:
                        self.assertFalse(any(name == b or name.startswith(b + ".") for b in banned),
                                         (path, name))

    def test_no_privileged_player_api(self):
        for interface in (WorldView, ActionPort, SyntheticWorld, ScriptedActions):
            self.assertFalse(set(dir(interface)) & {"set_block", "fill", "teleport", "spawn_entity",
                                                    "save", "command", "force"})
