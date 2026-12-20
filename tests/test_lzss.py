"""Tests unitaires pour tools/lzss.py (synthétiques + optionnel YKW3_ROM_PATH)."""

from __future__ import annotations

import os
import struct
import unittest

from tools import lzss


class TestLzss(unittest.TestCase):
    def test_uncompressed_noop_lzss_raises_or_rejects_short(self) -> None:
        with self.assertRaises((ValueError, lzss.LZSSError)):
            lzss.decompress(b"\x00\x01\x02")

    def test_reverse_lzss_literal_only_block(self) -> None:
        # 4 literal bytes, flags=0x00, top=9 (footer 8 + flags 1), bottom=9, extra=0
        payload = b"ABCD"
        flags = b"\x00"
        footer = struct.pack("<II", (9 << 24) | 9, 0)
        blob = payload + flags + footer
        out = lzss.decompress(blob)
        self.assertEqual(out, blob)

    @unittest.skipUnless(os.environ.get("YKW3_ROM_PATH"), "YKW3_ROM_PATH not set")
    def test_real_rom_exheader_and_ncch(self) -> None:
        rom = os.environ["YKW3_ROM_PATH"]
        with open(rom, "rb") as fh:
            fh.seek(0x100)
            self.assertEqual(fh.read(4), b"NCSD")
            fh.seek(0x4150)
            self.assertEqual(fh.read(10), b"CTR-P-ALZP")


if __name__ == "__main__":
    unittest.main()
