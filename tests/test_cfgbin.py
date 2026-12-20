"""Tests unitaires pour tools/cfgbin.py et tools/validate.py (synthétiques + optionnel YKW3_DIR)."""

from __future__ import annotations

import os
import struct
import unittest
import zlib
from pathlib import Path

from tools import cfgbin, validate


def build_synthetic_cfgbin(
    tag_name: str,
    rows: list[list[int | float | str]],
    types: list[int],
    *,
    encoding: str = "utf-8",
) -> bytes:
    """Construit un tampon T2b-32 valide avec drapeau d'encodage YKW3 à `buf[-0x0A]`."""
    str_buf = bytearray()
    str_offs: dict[str, int] = {}

    def add_str(s: str) -> int:
        if s not in str_offs:
            str_offs[s] = len(str_buf)
            str_buf.extend(s.encode(encoding) + b"\x00")
        return str_offs[s]

    tag_crc = zlib.crc32(tag_name.encode("ascii")) & 0xFFFFFFFF
    fields = len(types)
    type_bytes = (1 + (fields + 3) // 4 + 3) // 4 * 4
    body = bytearray()
    for row in rows:
        body.extend(struct.pack("<I", tag_crc))
        mask = bytearray(type_bytes)
        mask[0] = fields
        for idx, ft in enumerate(types):
            mask[1 + (idx // 4)] |= (ft & 3) << ((idx % 4) * 2)
        body.extend(mask)
        for val, ft in zip(row, types):
            if ft == 0:
                body.extend(struct.pack("<i", add_str(str(val))))
            elif ft == 2:
                body.extend(struct.pack("<f", float(val)))
            else:
                body.extend(struct.pack("<i", int(val)))

    # Align to 16 bytes
    pad_len = (-len(body)) % 16
    body.extend(b"\xFF" * pad_len)
    str_off = 0x10 + len(body)
    str_sz = len(str_buf)
    str_pad = (-str_sz) % 16
    hdr = struct.pack("<4I", len(rows), str_off, str_sz, len(str_offs))

    footer = bytearray(0x10)
    struct.pack_into("<I", footer, 0, cfgbin.FOOTER_MAGIC)
    footer[5] = 0x01  # -0x0B : toujours 0x01 dans YKW3
    footer[6] = 0x01 if encoding == "utf-8" else 0x00  # -0x0A : drapeau réel YKW3

    return hdr + bytes(body) + bytes(str_buf) + (b"\x00" * str_pad) + bytes(footer)


class TestCfgBinAndValidate(unittest.TestCase):
    def test_utf8_and_cp932_footer_encoding_flag(self) -> None:
        buf_utf8 = build_synthetic_cfgbin("TEST_TAG", [["café", 42]], [0, 1], encoding="utf-8")
        self.assertEqual(cfgbin.footer_encoding(buf_utf8), "utf-8")
        info = cfgbin.analyze_cfgbin(buf_utf8)
        self.assertEqual(info["format"], "t2b-32")
        self.assertEqual(info["encoding"], "utf-8")

        buf_cp932 = build_synthetic_cfgbin("TEST_TAG", [["看板", 7]], [0, 1], encoding="cp932")
        self.assertEqual(cfgbin.footer_encoding(buf_cp932), "cp932")
        strings = cfgbin.read_string_table(buf_cp932)
        self.assertIn("看板", strings.values())

    def test_validate_table_passes_and_catches_bad_product(self) -> None:
        buf = build_synthetic_cfgbin("ROW_INFO", [[1, 10], [2, 20], [3, 30]], [1, 1], encoding="utf-8")
        info = cfgbin.analyze_cfgbin(buf)
        tcrc = f"0x{zlib.crc32(b'ROW_INFO') & 0xFFFFFFFF:08X}"
        spec = {
            "file": "synth.cfg.bin",
            "size": info["size"],
            "nodes": info["nodes"],
            "string_table_offset": info["string_table_offset"],
            "string_table_size": info["string_table_size"],
            "encoding": info["encoding"],
            "node_walk_gap_bytes": info["node_walk_gap_bytes"],
            "tags": {"ROW_INFO": info["tags"][tcrc]},
        }
        self.assertEqual(validate.validate_table(buf, spec), [])

        bad_spec = dict(spec)
        bad_spec["tags"] = {"ROW_INFO": dict(spec["tags"]["ROW_INFO"], section_size=999)}
        errs = validate.validate_table(buf, bad_spec)
        self.assertTrue(any("section_size" in e for e in errs))

    @unittest.skipUnless(os.environ.get("YKW3_DIR"), "YKW3_DIR not set")
    def test_validate_real_extracted_dir(self) -> None:
        rc = validate.main(["--dir", os.environ["YKW3_DIR"], "--strict"])
        self.assertEqual(rc, 0)


if __name__ == "__main__":
    unittest.main()
