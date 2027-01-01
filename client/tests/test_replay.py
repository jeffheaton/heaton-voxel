import json
import tempfile
import unittest
from pathlib import Path

from heaton_voxel_client.replay import MAX_EVENTS, MAX_FILE, load_course, load_replay, replay
from heaton_voxel_client.testing import ManualClock
from heaton_voxel_client.wire import (
    MAX_PAYLOAD, TARGET, Direction, PacketEnvelope, State,
)

DATA = Path(__file__).resolve().parents[2] / "fixtures" / "client"


class ReplayTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "bad.json"
        self.good = DATA / "status-v1.json"

    def test_reproducible(self):
        clock = ManualClock()
        frames = load_replay(self.good)
        times = []
        for frame in replay(frames, clock):
            times.append(clock.now_ms)
            packet = frame.envelope
            self.assertNotIn("payload", repr(packet))
            self.assertEqual(frame.expected.name, TARGET.describe(packet).name)
            if frame.expected.fields:
                self.assertEqual(dict(frame.expected.fields)["time"],
                                 int.from_bytes(packet.payload, "big", signed=True))
        self.assertEqual(times, [0, 5, 21, 21])
        self.assertEqual(frames, tuple(replay(load_replay(self.good), ManualClock())))
        with self.assertRaises(ValueError):
            next(replay(frames, clock))

    def test_rejects_bad_descriptors(self):
        for protocol, state, direction, number, payload in [
            (5141, State.STATUS, Direction.SERVERBOUND, 0, b""),
            (779, State.STATUS, Direction.CLIENTBOUND, 0, b""),
            (779, State.PLAY, Direction.CLIENTBOUND, 1, bytes(8)),
            (779, State.STATUS, Direction.CLIENTBOUND, 1, bytes(7)),
            (779, State.STATUS, Direction.SERVERBOUND, 0, b"x"),
            (779, State.STATUS, Direction.CLIENTBOUND, -1, b""),
            (779, State.STATUS, Direction.CLIENTBOUND, 1, bytes(MAX_PAYLOAD + 1)),
        ]:
            with self.assertRaises(ValueError):
                TARGET.describe(PacketEnvelope(protocol, state, direction, number, payload))

    def test_bounded_reader(self):
        for data in [b" " * (MAX_FILE + 1), b"[" * 1000, b'{"k":1,"k":2}', b"\xff", b'{"']:
            self.path.write_bytes(data)
            with self.assertRaises(ValueError):
                load_replay(self.path)
        for changes in [dict(schema=True), dict(schema=2), dict(protocol=5141),
                        dict(policy="privileged"), dict(source="capture"),
                        dict(events=[{}] * (MAX_EVENTS + 1)), dict(events=[])]:
            self.path.write_text(json.dumps({**json.loads(self.good.read_text()), **changes}))
            with self.assertRaises(ValueError):
                load_replay(self.path)

    def test_bad_events(self):
        for changes in [dict(sequence=1), dict(sequence=3), dict(at_ms=-1), dict(id=True),
                        dict(extra=0), dict(hex="ab " * 8), dict(hex="aa" * 9), dict(hex="f"),
                        dict(hex="xx"), dict(hex=""), dict(direction="other"),
                        dict(expected={"name": "minecraft:ping_request", "fields": {"time": 2**63}})]:
            doc = json.loads(self.good.read_text())
            doc["events"][1].update(changes)
            self.path.write_text(json.dumps(doc))
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                load_replay(self.path)
        doc = json.loads(self.good.read_text())
        doc["events"][-1]["at_ms"] = 10
        self.path.write_text(json.dumps(doc))
        with self.assertRaises(ValueError):
            load_replay(self.path)

    def test_bad_course(self):
        for changes in [dict(schema=99), dict(bounds=[32, -16]), dict(entities=[[]]),
                        dict(columns=[[0, 0, 32, ["stone"]]]), dict(chunks=[]),
                        dict(entities={}), dict(columns=""), dict(collision_cases={}),
                        dict(chunks=[[0, 0, "unloaded", [0]]]),
                        dict(chunks=[[0, 0, "known", [99]]]),
                        dict(columns=[[0, 0, 0, ["air"]]] * 2)]:
            doc = json.loads((DATA / "course-v1.json").read_text())
            self.path.write_text(json.dumps({**doc, **changes}))
            with self.assertRaises(ValueError):
                load_course(self.path)
