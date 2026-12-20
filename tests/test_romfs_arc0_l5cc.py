"""Tests unitaires pour tools/l5cc.py et tools/arc0_extract.py."""

from __future__ import annotations

import os
import struct
import unittest
from pathlib import Path

from tools import arc0_extract, l5cc


class TestL5ccAndArc0(unittest.TestCase):
    def test_l5cc_method0_raw(self) -> None:
        payload = b"LEVEL5_RAW_TEST_DATA"
        blob = struct.pack("<I", (len(payload) << 3) | 0) + payload
        method, dec_sz = l5cc.inspect_l5_header(blob)
        self.assertEqual(method, 0)
        self.assertEqual(dec_sz, len(payload))
        self.assertEqual(l5cc.decompress_l5(blob), payload)

    def test_l5cc_method1_lz10_literals(self) -> None:
        payload = b"ABCDEFGH"
        blob = struct.pack("<I", (len(payload) << 3) | 1) + b"\x00" + payload
        self.assertEqual(l5cc.decompress_l5(blob), payload)

    @unittest.skipUnless(os.environ.get("YKW3_WORK_DIR"), "YKW3_WORK_DIR not set")
    def test_real_yw_a_fa_header(self) -> None:
        fa = Path(os.environ["YKW3_WORK_DIR"]) / "yw_a.fa"
        hdr = arc0_extract.read_arc0_header(fa)
        self.assertEqual(hdr.dir_count, 8033)
        self.assertEqual(hdr.file_count, 53128)


if __name__ == "__main__":
    unittest.main()
