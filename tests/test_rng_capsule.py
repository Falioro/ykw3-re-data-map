"""Tests unitaires pour tools/rng.py, tools/yw_save.py et tools/capsule.py."""

from __future__ import annotations

import os
import struct
import unittest
from pathlib import Path

from tools import capsule, rng, yw_save


class TestRngSaveCapsule(unittest.TestCase):
    def test_lcg_matches_ykw3_constants(self) -> None:
        gen = rng.Lcg(1)
        s1 = (1 * 0x0019660D + 0x3C6EF35F) & 0xFFFFFFFF
        self.assertEqual(gen.next_u32(), s1)
        s2 = (s1 * 0x0019660D + 0x3C6EF35F) & 0xFFFFFFFF
        self.assertEqual(gen.next_u16(), s2 >> 16)

    def test_xorshift128_seed_and_float_bounds(self) -> None:
        a = rng.Xorshift128.from_seed(0x12345678)
        b = rng.Xorshift128.from_seed(0x12345678)
        self.assertEqual(a.next_u32(), b.next_u32())
        f = a.next_float_range(10.0, 20.0)
        self.assertGreaterEqual(f, 10.0)
        self.assertLessEqual(f, 20.0)
        self.assertEqual(a.next_float_range(5.0, 5.0), 0.0)

    def test_mt19937_fallback_seed_zero(self) -> None:
        m0 = rng.Mt19937(0)
        mf = rng.Mt19937(rng.MT_FALLBACK_SEED)
        self.assertEqual(m0.next_u32(), mf.next_u32())

    def test_aes128_fips197_vector_and_ctr_roundtrip(self) -> None:
        key = bytes.fromhex("2b7e151628aed2a6abf7158809cf4f3c")
        pt = bytes.fromhex("3243f6a8885a308d313198a2e0370734")
        expected = bytes.fromhex("3925841d02dc09fbdc118597196a0b32")
        rks = yw_save.aes128_expand_key(key)
        self.assertEqual(yw_save.aes128_encrypt_block(pt, rks), expected)

        msg = b"ykw3 synthetic save payload 1234567890"
        nonce = b"\x01\x02\x03\x04\x05\x06\x07\x08\x09\x0a\x0b\x0c"
        ct = yw_save.aes128_ctr_xor(msg, key, nonce)
        self.assertNotEqual(ct, msg)
        self.assertEqual(yw_save.aes128_ctr_xor(ct, key, nonce), msg)

    def test_ywcipher_head_yw_roundtrip(self) -> None:
        plain = b"\xfe\xff\x9c\x0c" + b"\x00" * 28 + b"Nate\x00\x00\x00\x00" + b"\x00" * 16 + b"\xff\xfe\x33\x0c"
        enc = yw_save.encrypt_head_yw(plain, seed=0x5E8FD1F8)
        self.assertEqual(len(enc), len(plain) + 8)
        self.assertNotEqual(enc[:-8], plain)
        self.assertEqual(yw_save.decrypt_head_yw(enc), plain)
        # Tampered CRC must fail
        with self.assertRaises(ValueError):
            yw_save.decrypt_head_yw(bytes([enc[0] ^ 0xFF]) + enc[1:])

    @unittest.skipUnless(os.environ.get("YKW3_HEAD_YW"), "YKW3_HEAD_YW not set")
    def test_real_head_yw_decrypt(self) -> None:
        buf = Path(os.environ["YKW3_HEAD_YW"]).read_bytes()
        dec = yw_save.decrypt_head_yw(buf)
        self.assertEqual(dec[:2], b"\xfe\xff")
        self.assertEqual(dec[-4:-2], b"\xff\xfe")

    def test_aes128_ccm_roundtrip_and_section_parser(self) -> None:
        key = bytes(range(16))
        nonce = bytes(range(12))
        # Minimal synthetic 0xFFFE container with 1 leaf section
        leaf = struct.pack("<HHI", 0xFFFE, 0x0C9C, (4 << 8) | 0x01) + b"\x01\x02\x03\x04" + b"\xfe\xff\xff\xff"
        root = struct.pack("<HHI", 0xFFFE, 0x0000, (len(leaf) << 8) | 0xF1) + leaf + b"\xfe\xff\xff\xff"
        inner_enc = yw_save.encrypt_head_yw(root, 0x12345678)
        mac, ct = yw_save.aes128_ccm_encrypt(key, nonce, inner_enc)
        pt = yw_save.aes128_ccm_decrypt(key, nonce, mac, ct)
        self.assertEqual(pt, inner_enc)
        plain = yw_save.decrypt_head_yw(pt)
        secs = yw_save.parse_save_sections(plain)
        self.assertEqual([(s["id"], s["size"], s["is_container"]) for s in secs], [(0xF1, len(leaf), True), (0x01, 4, False)])

    @unittest.skipUnless(
        os.environ.get("YKW3_HEAD_YW") and os.environ.get("YKW3_GAME_YW"),
        "Set YKW3_HEAD_YW and YKW3_GAME_YW to verify real game1.yw decryption",
    )
    def test_real_game_yw_decrypt(self) -> None:
        head_plain = yw_save.decrypt_head_yw(Path(os.environ["YKW3_HEAD_YW"]).read_bytes())
        game_plain = yw_save.decrypt_game_yw(Path(os.environ["YKW3_GAME_YW"]).read_bytes(), head_plain)
        secs = yw_save.parse_save_sections(game_plain)
        self.assertEqual(len(secs), 46)
        self.assertEqual(secs[0]["id"], 0xF1)

    def test_capsule_weighted_roll(self) -> None:
        rows = [(101, 20), (102, 30), (103, 50)]
        self.assertEqual(capsule.roll_weighted_prize(rows, 0), 101)
        self.assertEqual(capsule.roll_weighted_prize(rows, 19), 101)
        self.assertEqual(capsule.roll_weighted_prize(rows, 20), 102)
        self.assertEqual(capsule.roll_weighted_prize(rows, 50), 103)
        self.assertEqual(capsule.roll_weighted_prize(rows, 199), 103)


if __name__ == "__main__":
    unittest.main()
