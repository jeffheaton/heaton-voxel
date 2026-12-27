"""Exercise the bundled agent skill through the public CLI and installed scripts."""

import contextlib
import io
import json
import os
import re
import runpy
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from heaton_voxel import MinecraftSave
from heaton_voxel.__main__ import main
from heaton_voxel.craft import Builder
from tests.test_world import make_save


def contents(root):
    return {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()}


class SkillTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.claude = self.root / ".claude/skills/heaton-voxel"
        self.codex = self.root / ".agents/skills/heaton-voxel"
        env = patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": ""})
        env.start()
        self.addCleanup(env.stop)
        home = patch.object(Path, "home", return_value=self.root)
        home.start()
        self.addCleanup(home.stop)

    def install(self, *args, code=0):
        output = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            result = main(["skill", "install", *args])
        self.assertEqual(result, code, output.getvalue())
        return output.getvalue()

    def test_both_personal_targets_and_reinstall(self):
        preview = self.install("--dry-run")
        self.assertIn(str(self.claude), preview)
        self.assertIn(str(self.codex), preview)
        self.assertEqual(list(self.root.iterdir()), [])
        self.install()
        self.assertEqual(contents(self.claude), contents(self.codex))
        entry = self.codex / "SKILL.md"
        self.assertIn(sys.executable, entry.read_text(encoding="utf-8"))
        before = entry.stat().st_mtime_ns
        self.assertIn("Already current", self.install())
        self.assertEqual(entry.stat().st_mtime_ns, before)

    def test_custom_claude_root_and_project_scope(self):
        os.environ["CLAUDE_CONFIG_DIR"] = str(self.root / "custom")
        self.install("--target", "claude")
        self.assertTrue((self.root / "custom/skills/heaton-voxel/SKILL.md").is_file())
        self.assertFalse(self.codex.exists())
        self.assertFalse(self.claude.exists())
        self.install("--project", str(self.root))
        self.assertEqual(contents(self.claude), contents(self.codex))
        entry = (self.codex / "SKILL.md").read_text(encoding="utf-8")
        self.assertNotIn(sys.executable, entry)
        self.assertIn("name: heaton-voxel", entry)
        for link in re.findall(r"\]\(([^)]+)\)", entry):
            self.assertTrue((self.codex / link).is_file(), link)

    def test_conflict_precedes_any_write_and_update_preserves_other_files(self):
        self.install("--target", "codex")
        self.assertFalse(self.claude.exists())
        guide = self.codex / "references/building.md"
        original = guide.read_bytes()
        guide.write_bytes(b"edited")
        extra = self.codex / "notes.md"
        extra.write_bytes(b"mine")
        self.assertIn("--update", self.install(code=1))
        self.assertFalse(self.claude.exists())
        self.install("--update", "--dry-run")
        self.assertEqual(guide.read_bytes(), b"edited")
        self.install("--update")
        self.assertEqual(guide.read_bytes(), original)
        self.assertEqual(extra.read_bytes(), b"mine")

    def test_no_updates_through_symlinks(self):
        elsewhere = self.root / "other"
        elsewhere.mkdir()
        self.codex.mkdir(parents=True)
        try:
            (self.codex / "scripts").symlink_to(elsewhere, target_is_directory=True)
        except OSError as exc:
            self.skipTest(f"symlinks unavailable: {exc}")
        self.install("--update", code=1)
        self.assertFalse(self.claude.exists())
        self.assertEqual(list(elsewhere.iterdir()), [])

    def run_script(self, script, *args, success=True):
        cmd = [sys.executable, "-B", str(self.claude / "scripts" / script), *args]
        env = dict(os.environ, PYTHONPATH=str(Path(__file__).resolve().parents[1]))
        result = subprocess.run(cmd, cwd=self.root, env=env, capture_output=True, text=True)
        self.assertEqual(result.returncode == 0, success, result.stderr)
        return result.stdout if success else result.stderr

    def lot_with_hazards(self):
        """A one-block drop outside the house and a torch beyond the walk box."""
        self.install("--project", str(self.root))
        world = self.root / "ledge"
        make_save(str(world), [(0, 0)], player=(15.5, 64.0, 15.5))
        save = MinecraftSave.load(world)
        save.fill((0, 62, 0), (15, 63, 15), "minecraft:stone")
        save.set_block(1, 63, 8, "minecraft:air")
        save.set_block(0, 66, 6, "minecraft:torch")
        save.rebuild_heightmaps((0, 0, 0), (15, 0, 15))
        save.save()
        return world

    def test_existing_ledge_and_unsupported_torch_are_reported_and_allowed(self):
        world = self.lot_with_hazards()
        before = contents(world)
        out = self.root / "preview"
        report = self.run_script("preview_build.py", world, "3", "63", "4", out)
        self.assertIn("Existing one-way cells without jumping: 1, first (1, 62, 8)", report)
        self.assertNotIn("one-way cells with jumping", report)
        self.assertIn("Existing block faults near the build: 1", report)
        self.assertTrue((out / "after.png").is_file())
        self.assertEqual(contents(world), before)

    def test_existing_hazards_do_not_excuse_new_ones_or_a_blocked_interior(self):
        world = self.lot_with_hazards()
        before = contents(world)
        out = self.root / "preview"
        script = runpy.run_path(str(self.codex / "scripts/preview_build.py"))
        finish = Builder.finish
        # Add real edits to the recipe just before its normal finish and checks.
        # Moving the drop keeps the total unchanged. Swapping torches keeps
        # both the fault kind and position unchanged.
        cases = [
            ([(1, 63, 8, "stone"), (13, 63, 8, "air")],
             "New one-way cells without jumping: 1, first (13, 62, 8)"),
            ([(0, 66, 6, "soul_torch")], "New block faults: 1, first (0, 66, 6)"),
            ([(7, 64, 9, "stone"), (7, 65, 9, "stone")], "No round trip without jumping"),
        ]
        for edits, message in cases:
            def finish_with_edits(builder):
                for x, y, z, block in edits:
                    builder.fill((x, y, z), (x, y, z), "minecraft:" + block)
                return finish(builder)

            with self.subTest(edits=edits), patch.object(Builder, "finish", finish_with_edits):
                with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(ValueError) as exc:
                    script["preview"](world, 3, 63, 4, out)
                self.assertIn(message, str(exc.exception))
                self.assertFalse(out.exists())
                self.assertEqual(contents(world), before)

    def test_real_survey_and_cottage_preview_leave_the_world_intact(self):
        self.install("--project", str(self.root))
        world = self.root / "sample world"
        make_save(str(world), [(0, 0)], player=(15.5, 64.0, 15.5))
        s = MinecraftSave.load(world)
        s.fill((0, 63, 0), (15, 63, 15), "minecraft:stone")
        s.rebuild_heightmaps((0, 0, 0), (15, 0, 15))
        s.save()
        before = contents(world)
        report = json.loads(self.run_script("inspect_world.py", world, "--radius", "1"))
        self.assertEqual(report["player_block"], [15, 64, 15])
        self.assertEqual(report["ground_y"], [63, 63])
        self.assertEqual(report["missing"], {"ungenerated": 5})
        out = self.root / "preview"
        explicit = json.loads(self.run_script(
            "inspect_world.py", world, "--at", "8", "8", "--radius", "2",
            "--step", "2", "--dimension", "minecraft:overworld"))
        self.assertEqual(explicit["surface_counts"], {"stone": 9})
        self.assertIsNone(explicit["player_block"])
        args = ("preview_build.py", world, "3", "63", "4")
        self.assertIn("outside the save", self.run_script(*args, world / "out", success=False))
        failed = self.run_script("preview_build.py", world, "3", "64", "4", out,
                                 success=False)
        self.assertIn("Check lot", failed)
        self.assertFalse(out.exists())
        self.run_script(*args, out)
        images = contents(out)
        names = ("before", "after", "front", "floor")
        self.assertEqual(set(images), {Path(f"{n}.png") for n in names})
        self.assertNotEqual(images[Path("before.png")], images[Path("after.png")])
        for data in images.values():
            self.assertTrue(data.startswith(b"\x89PNG\r\n\x1a\n"))
        self.assertEqual(contents(world), before)
        self.assertFalse((world / "worksites").exists())
