"""Tests unitaires synthétiques pour tools/xq.py (XQ32 & XPCK)."""

from __future__ import annotations

import struct
import unittest
import zlib

from tools import xq


def _l5_raw(payload: bytes) -> bytes:
    """Emballe `payload` en bloc L5CC méthode 0 (non compressé), aligné sur 4 octets."""
    hdr = struct.pack("<I", (len(payload) << 3) | 0)
    out = hdr + payload
    pad = (-len(out)) % 4
    return out + (b"\x00" * pad)


class TestXqAndXpck(unittest.TestCase):
    def test_parse_synthetic_xq32(self) -> None:
        b_func = _l5_raw(b"\x01" * 24)
        b_jump = _l5_raw(b"\x02" * 12)
        b_instr = _l5_raw(b"\x03" * 24)  # 2 * 12
        b_arg = _l5_raw(b"\x04" * 8)     # 1 * 8
        b_str = _l5_raw(b"Main\x00Hello\x00")

        off = 0x20
        fo = off // 4; off += len(b_func)
        jo = off // 4; off += len(b_jump)
        io = off // 4; off += len(b_instr)
        ao = off // 4; off += len(b_arg)
        so = off // 4; off += len(b_str)

        hdr = struct.pack("<4s10H8x", b"XQ32", 1, fo, jo, 1, io, 2, ao, 1, 0, so)
        buf = hdr + b_func + b_jump + b_instr + b_arg + b_str

        res = xq.parse_xq32(buf)
        self.assertEqual(res["sizes"]["func"], 24)
        self.assertEqual(res["sizes"]["jump"], 12)
        self.assertEqual(res["sizes"]["instr"], 24)
        self.assertEqual(res["sizes"]["arg"], 8)
        self.assertEqual(res["strings"], ["Main", "Hello"])

    def test_parse_synthetic_xpck(self) -> None:
        fname = b"test.bin\x00"
        names_l5 = _l5_raw(fname)
        payload = b"ABCD1234"
        info_off = 0x14
        info_sz = 12
        name_off = info_off + info_sz
        name_sz = len(names_l5)
        data_off = name_off + name_sz
        data_sz = len(payload)

        crc = zlib.crc32(b"test.bin") & 0xFFFFFFFF
        entry = struct.pack("<IHHHBB", crc, 0, 0, len(payload), 0, 0)
        hdr = struct.pack(
            "<4sHHHHHHI",
            b"XPCK",
            (2 << 12) | 1,
            info_off // 4,
            name_off // 4,
            data_off // 4,
            info_sz // 4,
            name_sz // 4,
            data_sz // 4,
        )
        buf = hdr + entry + names_l5 + payload
        res = xq.parse_xpck(buf)
        self.assertEqual(res["file_count"], 1)
        self.assertEqual(res["entries"][0].name, "test.bin")
        self.assertEqual(res["entries"][0].size, 8)
        self.assertEqual(res["entries"][0].crc32, crc)


if __name__ == "__main__":
    unittest.main()
