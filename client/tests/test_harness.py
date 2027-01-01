import hashlib
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

# The harness belongs to the checkout, outside the installed client.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness
sys.path.pop(0)


class HarnessTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        temp = patch.object(tempfile, "tempdir", str(self.base))
        temp.start()
        self.addCleanup(temp.stop)
        process = patch.object(harness.subprocess, "run")
        self.run_java = process.start()
        self.addCleanup(process.stop)
        self.jar = self.base / "dummy"
        self.jar.write_bytes(b"synthetic")
        self.build = replace(harness.BUILDS["paper"], size=9,
                             digest=hashlib.sha256(b"synthetic").hexdigest())

    def test_fresh_reset(self):
        for build in harness.BUILDS.values():
            first = harness.prepare(build)
            marker = first / "world"
            marker.write_text("leave alone")
            second = harness.prepare(build)
            self.assertNotEqual(first, second)
            self.assertEqual(marker.read_text(), "leave alone")
            self.assertFalse((second / "eula.txt").exists())
            config = (second / "server.properties").read_text()
            for line in ("server-ip=127.0.0.1", "online-mode=true", "white-list=true",
                         "gamemode=survival", "enable-rcon=false", "enable-query=false"):
                self.assertIn(line, config.splitlines())
            with self.assertRaises(ValueError):
                harness.start(build, second, self.jar, sys.executable)
            self.run_java.assert_not_called()

    def test_refuse_tampering(self):
        for filename, value in [("eula.txt", "eula=false"), ("server.properties", "online-mode=false"),
                                ("plugins", ""), ("world", ""), ("build.txt", "unknown")]:
            root = harness.prepare(self.build)
            (root / "eula.txt").write_text("eula=true")
            (root / filename).write_text(value)
            with self.assertRaises(ValueError):
                harness.start(self.build, root, self.jar, sys.executable)
        self.run_java.assert_not_called()

    def test_wrong_jar(self):
        for build in (harness.BUILDS["paper"], replace(self.build, digest="0" * 64)):
            root = harness.prepare(build)
            (root / "eula.txt").write_text("eula=true")
            with self.assertRaises(ValueError):
                harness.start(build, root, self.jar, sys.executable)
        self.run_java.assert_not_called()

    def test_mock_start_is_single_use(self):
        root = harness.prepare(self.build)
        (root / "eula.txt").write_text("eula=true")
        self.run_java.return_value.returncode = 7
        self.assertEqual(harness.start(self.build, root, self.jar, sys.executable), 7)
        self.assertEqual(self.run_java.call_args.kwargs["cwd"], root)
        self.assertEqual(self.run_java.call_args.args[0][-3:], ["-jar", "server.jar", "nogui"])
        with self.assertRaises(ValueError):
            harness.start(self.build, root, self.jar, sys.executable)
        self.run_java.assert_called_once()
