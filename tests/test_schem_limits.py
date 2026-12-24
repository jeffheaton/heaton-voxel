"""The size a schematic file claims, held against what is in it.

A box is three numbers in its file, and deflate packs up to 1,032 bytes into
one, so a hundred bytes can ask for any amount of memory. These hold
``Schematic.load`` to setting memory aside for what a file holds rather than
what it claims, and to its two limits, ``max_bytes`` and ``max_cells``. The
files are the conformance corpus's ``claimed_sizes``, which every port reads.
"""

from __future__ import annotations

import gzip
import json
import os
import shutil
import sys
import tempfile
import tracemalloc
import unittest
import zlib

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

from heaton_voxel.nbt import (  # noqa: E402
    TAG_INT,
    NBTError,
    TagByteArray,
    TagCompound,
    TagInt,
    TagList,
    TagShort,
    _gzip_decompress,
    _zlib_decompress,
    encode,
)
from heaton_voxel.schem import Schematic  # noqa: E402
from heaton_voxel.schem.structure import STRUCTURE_VOID  # noqa: E402
from heaton_voxel.schem.support import _check_cells  # noqa: E402

with open(os.path.join(_ROOT, "fixtures", "conformance", "schem", "expected.json"),
          encoding="ascii") as _handle:
    _CLAIMS = json.load(_handle)["claimed_sizes"]

#: Why each refused case is, so that none passes for another's reason.
_REASONS = {
    "version 2, one block in a box of 500x256x500": "64000000 entries cannot take 1 bytes",
    "version 3, one block in a box of 500x256x500": "64000000 entries cannot take 1 bytes",
    "version 3, no blocks in a box of 2**32 cells": "4294967296 entries cannot take 0 bytes",
    "version 2, one block in the largest box": "281462092005375 entries cannot take 1 bytes",
    "version 3, more blocks than the box": "2 entries cannot take 11 bytes",
    "a litematic region of 1000x1000x1000 with one long":
        "holds 1 longs, 31250000 needed",
    "a litematic region of 2**32 cells with no longs": "holds 0 longs, 134217728 needed",
    "a litematic region longer than any schematic": "size -2147483648 along axis x, past 65535",
    "a litematic region past the last int": "reaching 2147483648 along axis x",
    "two litematic regions of one block, 650x640x650 apart":
        "a box of 270400000 cells and holds blocks for 2 of them",
    "a structure of 650x640x650 with one block":
        "a box of 270400000 cells and holds blocks for 1 of them",
    "a structure of the largest box with no blocks":
        "a box of 281462092005375 cells and holds blocks for 0 of them",
}


def _ints(values) -> TagList:
    return TagList([TagInt(v) for v in values], element_type=TAG_INT)


def _byte_array_root(count: int) -> bytes:
    """A root holding ``count`` zero bytes and nothing a schematic has."""
    array = TagByteArray()
    array.frombytes(bytes(count))
    return encode(TagCompound({"zeros": array}), "")


class _LimitTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp(prefix="hv-limits-")
        self.addCleanup(shutil.rmtree, self.folder, ignore_errors=True)

    def load(self, blob: bytes, **limits) -> Schematic:
        path = os.path.join(self.folder, "file")
        with open(path, "wb") as handle:
            handle.write(blob)
        return Schematic.load(path, **limits)

    def refused_within(self, most: int, reason: str, blob: bytes, **limits) -> None:
        """``blob`` is refused for ``reason`` with at most ``most`` bytes of
        memory in use at once."""
        tracemalloc.start()
        try:
            with self.assertRaisesRegex(NBTError, reason):
                self.load(blob, **limits)
            peak = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
        self.assertLess(peak, most)


class ClaimedSizeTests(_LimitTests):
    def test_a_box_the_file_has_no_blocks_for_is_refused_for_its_own_reason(self):
        refused = {case["name"]: case for case in _CLAIMS["cases"] if case["refused"]}
        self.assertEqual(set(refused), set(_REASONS))
        for name, case in refused.items():
            with self.subTest(name):
                self.refused_within(200_000, _REASONS[name], bytes.fromhex(case["nbt"]))

    def test_a_box_the_file_has_the_blocks_for_loads_cell_for_cell(self):
        loaded = [case for case in _CLAIMS["cases"] if not case["refused"]]
        self.assertEqual(len(loaded), 6)
        for case in loaded:
            with self.subTest(case["name"]):
                schematic = self.load(bytes.fromhex(case["nbt"]))
                self.assertEqual(list(schematic.size), case["size"])
                self.assertEqual(list(schematic.offset), case["offset"])
                self.assertEqual(len(schematic._blocks), schematic.volume)
                want = {(x, y, z): state for x, y, z, state in case["blocks"]}
                for x in range(schematic.width):
                    for y in range(schematic.height):
                        for z in range(schematic.length):
                            self.assertEqual(str(schematic.get_block(x, y, z)),
                                             want.get((x, y, z), STRUCTURE_VOID))

    def test_the_limits_hold_to_the_byte_and_the_cell(self):
        for case in _CLAIMS["cases"]:
            if case["refused"]:
                continue
            raw = bytes.fromhex(case["nbt"])
            width, height, length = case["size"]
            cells = width * height * length
            for how, blob in (("bare", raw), ("gzip", gzip.compress(raw)),
                              ("zlib", zlib.compress(raw))):
                with self.subTest(case["name"], how=how):
                    self.load(blob, max_bytes=len(raw), max_cells=cells)
                    with self.assertRaisesRegex(
                            NBTError, f"unpacks to more than {len(raw) - 1} bytes"):
                        self.load(blob, max_bytes=len(raw) - 1)
                    with self.assertRaisesRegex(
                            NBTError, f"a box of {cells} cells, and at most {cells - 1} "):
                        self.load(blob, max_cells=cells - 1)

    def test_cells_left_out_have_a_ceiling_and_cells_held_have_none(self):
        self.assertEqual({row["refused"] for row in _CLAIMS["left_out"]}, {True, False})
        for row in _CLAIMS["left_out"]:
            with self.subTest(**row):
                check = (row["cells"], row["held"], row["max_cells"], "claims")
                if row["refused"]:
                    with self.assertRaises(NBTError):
                        _check_cells(*check)
                else:
                    _check_cells(*check)

    def test_block_data_far_past_the_box_is_refused_before_it_is_unpacked(self):
        # a list of a million entries is 8 MB on its own
        data = TagByteArray()
        data.frombytes(bytes(1_000_000))
        root = TagCompound({
            "Version": TagInt(2), "DataVersion": TagInt(5023),
            "Width": TagShort(2), "Height": TagShort(1), "Length": TagShort(1),
            "Palette": TagCompound({"minecraft:stone": TagInt(0)}), "BlockData": data,
        })
        self.refused_within(5_000_000, "2 entries cannot take 1000000 bytes", encode(root, ""))

    def test_an_edge_no_schematic_has_is_still_refused_as_one(self):
        # the edges are checked first, so the reason given is theirs
        for size in ((0, 5, 5), (70000, 5, 5), (-3, -3, 100000)):
            root = TagCompound({
                "DataVersion": TagInt(5023), "size": _ints(size),
                "palette": _ints(()), "blocks": _ints(()),
            })
            with self.subTest(size), self.assertRaisesRegex(
                    NBTError, f"schematic width must be 1..65535, got {size[0]}"):
                self.load(encode(root, ""))


class UnpackingTests(_LimitTests):
    def test_a_small_file_is_unpacked_no_further_than_max_bytes(self):
        raw = _byte_array_root(32_000_000)
        for how, blob in (("gzip", gzip.compress(raw)), ("zlib", zlib.compress(raw))):
            with self.subTest(how):
                self.assertLess(len(blob), 40_000)
                self.refused_within(5_000_000, "unpacks to more than 1000000 bytes",
                                    blob, max_bytes=1_000_000)

    def test_unpacking_to_a_limit_is_unpacking(self):
        raw = bytes(range(256)) * 9000      # past one read of the gzip stream
        whole = gzip.compress(raw)
        for blob in (whole, whole + gzip.compress(b"and more"), whole + bytes(16)):
            want = gzip.decompress(blob)
            self.assertEqual(_gzip_decompress(blob, len(want)), want)
            self.assertIsNone(_gzip_decompress(blob, len(want) - 1))
        for blob in (zlib.compress(raw), zlib.compress(raw) + b"trailing", zlib.compress(b"")):
            want = zlib.decompress(blob)
            self.assertEqual(_zlib_decompress(blob, len(want)), want)
            if want:
                self.assertIsNone(_zlib_decompress(blob, len(want) - 1))

    def test_a_damaged_file_is_refused_as_it_was_without_limits(self):
        whole = gzip.compress(bytes(range(256)) * 9000)
        wrong_sum = whole[:-8] + bytes(4) + whole[-4:]
        for blob in (whole[:-20], wrong_sum, whole + b"trailing"):
            with self.assertRaises((EOFError, OSError)) as today:
                gzip.decompress(blob)
            with self.assertRaises(type(today.exception)):
                self.load(blob)
        cut = zlib.compress(bytes(range(256)) * 9000)[:-20]
        with self.assertRaisesRegex(NBTError, "is not gzip, zlib or bare NBT"):
            self.load(cut)


if __name__ == "__main__":
    unittest.main()
