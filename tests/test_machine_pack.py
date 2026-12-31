"""``tools/make_machine_pack.py``: the machines as schematic files.

What is held here: that every rule of the catalog has a file or a reason it
has none; that each file is a layout the game ran in every way a paste can
turn it; that a paste as the guide says to make it stands the machine where
its rule stands it; and that the guide says all it must, of every file, in a
page that needs nothing else. ``--check`` pastes all of them in all eight
turns, in seconds, and is the tool's own.
"""

from __future__ import annotations

import os
import re
import sys
import tempfile
import unittest

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _path in (_ROOT, os.path.join(_ROOT, "tools")):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import make_machine_pack as pack  # noqa: E402
from heaton_voxel.craft.build.machines import catalog, proven  # noqa: E402
from heaton_voxel.craft.build.machines.scenario import FRAMES  # noqa: E402
from heaton_voxel.nbt import NBTError  # noqa: E402
from heaton_voxel.schem import Schematic  # noqa: E402
from heaton_voxel.world import MinecraftSave  # noqa: E402
from tests import machine_scene  # noqa: E402


def entry(title: str) -> pack.Entry:
    return next(e for e in pack.PACK if e.title == title)


class PackTests(unittest.TestCase):
    def test_every_rule_has_a_file_or_a_reason_it_has_none(self):
        rules = {e.rule for e in catalog.RULES}
        packed = {e.rule for e in pack.PACK}
        self.assertEqual(packed | set(pack.LEFT_OUT), rules)
        self.assertEqual(packed & set(pack.LEFT_OUT), set())

    def test_every_file_has_a_name_any_system_can_hold(self):
        files = [e.file for e in pack.PACK]
        self.assertEqual(len({f.casefold() for f in files}), len(files))
        for name in files:
            with self.subTest(name=name):
                self.assertRegex(name, r"\A[A-Za-z0-9][A-Za-z0-9 ,-]*"
                                       r"[A-Za-z0-9]\.schem\Z")

    def test_every_file_is_a_layout_the_game_ran_every_way_it_turns(self):
        """The layout itself in all eight frames, or, for a row longer than
        any the game ran, its tiling at every count the tiled path asks."""
        turns = set(FRAMES)
        for e in pack.PACK:
            circuit = e.circuit()
            with self.subTest(title=e.title):
                digests = [circuit.layout_digest()]
                if digests[0] not in proven.VERDICTS:
                    counts = dict(
                        proven.TILINGS[circuit.tiling_digest()].counts)
                    digests = [counts[n] for n in (1, 2, 3)]
                for digest in digests:
                    self.assertEqual({(v.facing, v.mirrored)
                                      for v in proven.VERDICTS[digest]
                                      if v.outcome == "pass"}, turns)

    def test_only_what_reads_backward_is_kept_from_a_flip(self):
        self.assertEqual({e.rule for e in pack.PACK if not e.flips},
                         {"Calculator", "SevenSegment"})
        for e in pack.PACK:
            self.assertEqual("do not flip" in e.care, not e.flips, e.title)

    def test_the_iron_farm_comes_with_its_villagers_and_its_zombie(self):
        schematic = pack.schematic_of(entry("Iron farm"))
        self.assertEqual(sorted(str(t["id"]) for t in schematic.entities),
                         ["minecraft:villager"] * 3 + ["minecraft:zombie"])
        self.assertEqual(len({tuple(t["UUID"]) for t in schematic.entities}),
                         4)
        others = [e for e in pack.PACK if e.rule != "IronFarm"]
        self.assertFalse(any(pack.Stock.of(e) for e in others))


class PasteTests(unittest.TestCase):
    def test_a_paste_made_as_the_guide_says_stands_as_its_rule(self):
        """Dropped on the ground and sunk by the rows the guide names, by
        its low corner, turned and flipped: three depths, a machine with
        entities of its own and the one whose file adds some."""
        with tempfile.TemporaryDirectory() as directory:
            machine_scene.build(directory, pack.DATA_VERSION)
            save = MinecraftSave.load(directory)
            path = os.path.join(directory, "one.schem")
            for k, (title, rows, degrees, flipped) in enumerate((
                    ("Furnace array", 0, 180, False),
                    ("Painting door", 1, 90, True),
                    ("Trapdoor hatch", 4, 270, True),
                    ("Iron farm", 1, 90, False))):
                e = entry(title)
                with self.subTest(title=title):
                    self.assertEqual(pack.rows_in_the_ground(e.circuit()),
                                     rows)
                    pack.schematic_of(e).save(path)
                    corner = (-12, machine_scene.FLOOR + 1 - rows,
                              -12 + 14 * k)
                    self.assertEqual(pack.pasted(
                        save, e, Schematic.load(path), degrees, flipped,
                        corner), [])
                    placed = pack.placed_by(e, degrees, flipped, corner)
                    self.assertEqual(placed.box()[0], corner)
                    stood = save.entities_in(*placed.box()).entities
                    self.assertEqual(len(stood), len(placed.occupants)
                                     + len(pack.Stock.of(e)))


class GuideTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = pack.guide()

    def test_every_machine_is_in_it_once_with_how_deep_it_goes(self):
        articles = self.text.split("<article>")[1:]
        self.assertEqual(len(articles), len(pack.PACK))
        for group in pack.GROUPS:
            self.assertIn(f">{group}</h2>", self.text)
        ordered = [e for g in pack.GROUPS for e in pack.PACK if e.group == g]
        for article, e in zip(articles, ordered):
            with self.subTest(title=e.title):
                self.assertIn(f"<h3>{e.title}</h3>", article)
                self.assertIn("<svg ", article)
                rows = pack.rows_in_the_ground(e.circuit())
                self.assertIn(
                    "Hangs in the sky" if e.hangs else
                    f"Page Down {rows}&times;" if rows else
                    "Stands on the ground", article)

    def test_it_needs_nothing_but_itself(self):
        self.assertIsNone(re.search(r"<script|<img|<link|https?://|url\(",
                                    self.text))
        self.assertIn(proven.GAME_VERSION, self.text)

    def test_what_is_left_out_is_said(self):
        for why in pack.LEFT_OUT.values():
            self.assertIn(why, self.text.replace("&#x27;", "'"))


class WriteTests(unittest.TestCase):
    def test_a_directory_holding_anything_is_refused(self):
        with tempfile.TemporaryDirectory() as directory:
            kept = os.path.join(directory, "mine.txt")
            with open(kept, "w", encoding="utf-8") as out:
                out.write("mine")
            with self.assertRaises(NBTError) as caught:
                pack.write(directory)
            self.assertIn("is not empty", str(caught.exception))
            self.assertEqual(os.listdir(directory), ["mine.txt"])


if __name__ == "__main__":
    unittest.main()
