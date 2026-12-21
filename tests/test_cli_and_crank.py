"""Tests unitaires pour crank_predict.py, les décodeurs yw_save.py et les CLIs (v1.1.0)."""

from __future__ import annotations

import io
import json
import os
import struct
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from tools import crank_predict, yokai, yw_save


class TestCliAndCrankPredict(unittest.TestCase):
    def test_save_xorshift128_and_predict_draws(self) -> None:
        rng = crank_predict.SaveXorshift128.from_seed(0x12345678)
        st = tuple(rng.state)
        self.assertEqual(st[3], 0x03DF95B3)
        pool = [(0x11111111, 10), (0x22222222, 30), (0x33333333, 60)]
        draws = crank_predict.predict_draws(pool, (st[0], st[1], st[2], st[3]), steps=5)
        self.assertEqual(len(draws), 5)
        for d in draws:
            self.assertIn(d["prize_id"], {0x11111111, 0x22222222, 0x33333333})
            self.assertEqual(d["total_weight"], 100)

    def test_parse_head_slots_and_inventory_section(self) -> None:
        head = bytearray(0x120)
        struct.pack_into("<I", head, 0x0C, 0x4B604E91)
        struct.pack_into("<I", head, 0x10, 1)
        head[0x20:0x25] = b"Nate\x00"
        head[0x38:0x3F] = b"Hailey\x00"
        struct.pack_into("<I", head, 0x20 + 0x38, 0x3A888FD9)
        info = yw_save.parse_head_slots(bytes(head))
        self.assertEqual(info["protagonist_1"], "Nate")
        self.assertEqual(info["protagonist_2"], "Hailey")
        self.assertEqual(info["active_slot"], 1)

        inv = bytearray(36)
        struct.pack_into("<HHII", inv, 12, 0x2000, 3, 0x4F6B8097, 0)
        rows = yw_save.parse_inventory_section(bytes(inv))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["slot"], 1)
        self.assertEqual(rows[0]["qty"], 3)
        self.assertEqual(rows[0]["item_crc32"], 0x4F6B8097)

    def test_yokai_exact_exp_and_stat_cli(self) -> None:
        self.assertEqual(yokai.exp_to_next_level(2, 0), 7)
        self.assertEqual(yokai.exp_to_next_level(1, 0), 0)
        self.assertEqual(yokai.compute_stat_exact(30, 280, 1), 30)
        self.assertEqual(yokai.compute_stat_exact(30, 280, 99), 280)
        self.assertEqual(yokai.compute_stat_exact(30, 280, 99, iv1=999), 999)

        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = yokai.main(["exp", "--level", "10", "--curve", "0"])
        self.assertEqual(rc, 0)
        self.assertEqual(int(buf.getvalue().strip()), 10**3 - 9**3)

    @unittest.skipUnless(
        os.environ.get("YKW3_HEAD_YW") and os.environ.get("YKW3_GAME_YW"),
        "Set YKW3_HEAD_YW and YKW3_GAME_YW to test yw_save.py CLI on real save",
    )
    def test_yw_save_cli_inspect_real(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = yw_save.main(["inspect", os.environ["YKW3_HEAD_YW"], os.environ["YKW3_GAME_YW"], "--json"])
        self.assertEqual(rc, 0)
        data = json.loads(buf.getvalue())
        self.assertEqual(data["game"]["section_count"], 46)


if __name__ == "__main__":
    unittest.main()
