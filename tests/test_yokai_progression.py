"""Tests unitaires pour tools/yokai.py (Phase 3)."""

from __future__ import annotations

import os
import unittest
from pathlib import Path

from tools import yokai


class TestYokaiProgression(unittest.TestCase):
    def test_stat_linear_endpoints(self) -> None:
        self.assertEqual(yokai.compute_stat_linear(20, 118, 1), 20)
        self.assertEqual(yokai.compute_stat_linear(20, 118, 99), 118)
        self.assertEqual(yokai.compute_stat_linear(20, 118, 50, iv=5), 74)
        with self.assertRaises(ValueError):
            yokai.compute_stat_linear(20, 118, 100)

    @unittest.skipUnless(os.environ.get("YKW3_DIR"), "YKW3_DIR not set")
    def test_real_phase3_counts(self) -> None:
        ext = Path(os.environ["YKW3_DIR"])
        summary = yokai.summarize_yokai_tables(
            chara_base_buf=(ext / "data/res/character/chara_base_0.03.25.cfg.bin").read_bytes(),
            chara_param_buf=(ext / "data/res/character/chara_param_0.03.25.cfg.bin").read_bytes(),
            legend_buf=(ext / "data/res/character/legend_config_0.01.cfg.bin").read_bytes(),
            circle_buf=(ext / "data/res/character/yokai_circle_config_0.01s.cfg.bin").read_bytes(),
            aura_buf=(ext / "data/res/aura/aura_config_0.03.19.cfg.bin").read_bytes(),
        )
        self.assertEqual(summary["yokai_base"], 951)
        self.assertEqual(summary["chara_param"], 1156)
        self.assertEqual(summary["legendaries"], 8)
        self.assertEqual(summary["circles"], 30)
        self.assertEqual(summary["auras"], 97)


if __name__ == "__main__":
    unittest.main()
