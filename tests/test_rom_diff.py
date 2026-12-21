"""Tests unitaires pour tools/rom_diff.py, data/skus.json et validate.py --lang (v1.2.0)."""

from __future__ import annotations

import json
import os
import re
import struct
import unittest
from pathlib import Path

from tools import cfgbin, rom_diff, validate

ROOT = Path(__file__).resolve().parents[1]
SHA256_RE = re.compile(r"^[0-9A-F]{64}$")
EV_ID_RE = re.compile(r"^ev_[0-9a-f]{64}$")


class TestRomDiffAndSkus(unittest.TestCase):
    def test_parse_smdh_synthetic(self) -> None:
        blob = bytearray(0x36C0)
        blob[0:4] = b"SMDH"
        struct.pack_into("<H", blob, 0x04, 0)
        # EN slot (index 1 -> 0x08 + 0x200 = 0x208)
        short = "Yo-kai Watch 3".encode("utf-16-le")
        pub = "Nintendo".encode("utf-16-le")
        blob[0x208 : 0x208 + len(short)] = short
        blob[0x208 + 0x180 : 0x208 + 0x180 + len(pub)] = pub
        blob[0x2008 + 1] = 0x8A  # ESRB
        blob[0x2008 + 4] = 0x87  # PEGI_GEN
        struct.pack_into("<I", blob, 0x2018, 0x0C)  # EU+AU
        blob[0x202C] = 1
        blob[0x202D] = 1
        info = rom_diff.parse_smdh(bytes(blob))
        self.assertEqual(info.magic, "SMDH")
        self.assertEqual(info.regions, ["EU", "AU"])
        self.assertEqual(info.age_ratings["ESRB"], 0x8A)
        self.assertEqual(info.age_ratings["PEGI_GEN"], 0x87)
        self.assertEqual(info.eula_version, "1.1")
        self.assertEqual(info.titles["EN"]["short"], "Yo-kai Watch 3")
        self.assertEqual(info.titles["EN"]["publisher"], "Nintendo")

    def test_diff_code_buffers_redacts_sku_ranges(self) -> None:
        base = bytearray(0x828000)
        other = bytearray(0x828000)
        # Non-secret diff at 0x00105536
        base[0x005536:0x005538] = b"en"
        other[0x005536:0x005538] = b"de"
        # Secret 16B SKU ranges in .ro
        base[0x7A7B76:0x7A7B86] = b"A" * 16
        other[0x7A7B76:0x7A7B86] = b"B" * 16
        base[0x7A7BBE:0x7A7BCE] = b"C" * 16
        other[0x7A7BBE:0x7A7BCE] = b"D" * 16

        res = rom_diff.diff_code_buffers(bytes(base), bytes(other), redact=True)
        self.assertEqual(res["total_diff_bytes"], 34)
        self.assertEqual(res["range_count"], 3)
        by_start = {r["start_vaddr"]: r for r in res["ranges"]}
        self.assertEqual(by_start["0x00105536"]["other_ascii"], "de")
        self.assertTrue(by_start["0x008A7B76"]["redacted"])
        self.assertEqual(by_start["0x008A7B76"]["base_hex"], "<REDACTED_SKU_16B>")
        self.assertTrue(by_start["0x008A7BBE"]["redacted"])
        self.assertNotIn("41414141", json.dumps(res))
        self.assertNotIn("42424242", json.dumps(res))

    def test_skus_json_schema_and_hygiene(self) -> None:
        raw = (ROOT / "data" / "skus.json").read_text(encoding="utf-8")
        data = json.loads(raw)
        self.assertEqual(data["baseline_product_code"], "CTR-P-ALZP")
        skus = data["skus"]
        self.assertEqual(len(skus), 6)
        codes = {s["product_code"] for s in skus}
        self.assertEqual(
            codes,
            {"CTR-P-ALZP", "CTR-P-ALZF", "CTR-P-ALZD", "CTR-P-ALZI", "CTR-P-ALZS", "CTR-P-ALZE"},
        )
        for s in skus:
            self.assertRegex(s["code"]["compressed_sha256"], SHA256_RE)
            self.assertRegex(s["code"]["decompressed_sha256"], SHA256_RE)
            self.assertRegex(s["romfs"]["yw_a_sha256"], SHA256_RE)
            self.assertRegex(s["romfs"]["yw_lg_sha256"], SHA256_RE)
            self.assertRegex(s["rea_evidence_ids"]["byte_entropy"], EV_ID_RE)
            self.assertRegex(s["rea_evidence_ids"]["artifact_inventory"], EV_ID_RE)
            self.assertEqual(s["romfs"]["tables_validated_strict"], 98)
        self.assertRegex(data["rea_cross_sku"]["cluster_artifacts"], EV_ID_RE)
        self.assertEqual(data["us_data_region_flag"]["vaddr"], "0x00905D5D")
        self.assertNotIn("REDACTED_SKU", raw)

    def test_validate_localized_without_size_or_string_table_offset(self) -> None:
        # Build a minimal valid T2b buffer (UTF-8 flag at -0x0A)
        tag = b"TEST_ROW"
        crc = 0x12345678
        str_tbl = tag + b"\x00"
        header = struct.pack("<IIII", 1, 0x20, len(str_tbl), 1)
        node = struct.pack("<IB3xI", crc, 1, 0)  # 12 B (type=0 int, 1 field -> 4+4+4=12)
        pad1 = b"\x00" * (0x20 - len(header) - len(node))
        pad2 = b"\x00" * ((16 - (len(str_tbl) % 16)) % 16)
        # Key table (1 entry -> 16 B aligned)
        key_tbl = struct.pack("<II", crc, 0) + b"\x00" * 8
        footer = struct.pack("<I", cfgbin.FOOTER_MAGIC) + b"\x00\x01\x01\x00" + b"\x00" * 8
        buf = header + node + pad1 + str_tbl + pad2 + key_tbl + footer
        # Fix node_type byte for 1 int field (type=1 at offset 0x14)
        buf = bytearray(buf)
        buf[0x14] = 1
        buf[0x15] = 0x01  # 1 field, type nibble=1 (int)
        buf_b = bytes(buf)
        # Skip strict walk if synthetic differs; just verify missing size/string_table_offset does not KeyError
        spec = {
            "file": "test_de.cfg.bin",
            "encoding": "utf-8",
            "nodes": 1,
            "tags": {f"0x{crc:08X}": {"count": 1}},
        }
        try:
            errs = validate.validate_table(buf_b, spec)
            self.assertIsInstance(errs, list)
        except KeyError as exc:
            self.fail(f"validate_table raised KeyError without size/string_table_offset: {exc}")

    @unittest.skipUnless(os.environ.get("YKW3_ROMS_DIR"), "Set YKW3_ROMS_DIR to run real multi-ROM test")
    def test_real_roms_dir_present(self) -> None:
        roms_dir = Path(os.environ["YKW3_ROMS_DIR"])
        self.assertTrue(roms_dir.is_dir())


if __name__ == "__main__":
    unittest.main()
