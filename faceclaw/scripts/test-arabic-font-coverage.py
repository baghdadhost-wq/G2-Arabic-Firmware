#!/usr/bin/env python3
import runpy
import struct
import unittest
from pathlib import Path
audit = runpy.run_path(str(Path(__file__).with_name("arabic-font-coverage.py")))
lookup = audit["lookup"]
class CmapTest(unittest.TestCase):
    def test_format4_delta_and_zero_mapping(self):
        # Two single-value segments, including the required FFFF sentinel.
        data = struct.pack(">16H", 4, 32, 0, 4, 4, 1, 0, 0x628, 0xffff, 0,
                           0x628, 0xffff, (3-0x628)&0xffff, 1, 0, 0)
        self.assertEqual(lookup(4, data, 0x628), 3)
        self.assertEqual(lookup(4, data, 0x629), 0)
        self.assertEqual(lookup(4, data, 0xffff), 0)
    def test_format4_glyph_array(self):
        data = struct.pack(">18H", 4, 36, 0, 4, 4, 1, 0, 0x629, 0xffff, 0,
                           0x628, 0xffff, 2, 1, 4, 0, 7, 0)
        self.assertEqual(lookup(4, data, 0x628), 9)
        self.assertEqual(lookup(4, data, 0x629), 0)
    def test_format12(self):
        data = struct.pack(">HHIIIIII", 12, 0, 28, 0, 1, 0x1d165, 0x1d166, 8)
        self.assertEqual(lookup(12, data, 0x1d166), 9)
        self.assertEqual(lookup(12, data, 0x1d167), 0)
    def test_truncated_group_rejected(self):
        data = struct.pack(">HHIII", 12, 0, 16, 0, 1)
        with self.assertRaises(ValueError):
            lookup(12, data, 0x628)
if __name__ == "__main__":
    unittest.main()
