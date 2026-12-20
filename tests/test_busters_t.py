"""Tests unitaires pour tools/busters_t.py (Phase 4)."""

from __future__ import annotations

import os
import unittest
from pathlib import Path

from tools import busters_t


class TestBustersT(unittest.TestCase):
    @unittest.skipUnless(os.environ.get("YKW3_DIR"), "YKW3_DIR not set")
    def test_real_busters_t_counts(self) -> None:
        ext = Path(os.environ["YKW3_DIR"])
        summary = busters_t.summarize_busters_t(
            mission_buf=(ext / "data/res/hackslash/mission/mission_5.00.33.cfg.bin").read_bytes(),
            dungeon_buf=(ext / "data/res/map/random/dungeon_5.00.43.cfg.bin").read_bytes(),
            placement_buf=(ext / "data/res/map/random/placementpattern_5.00.38.cfg.bin").read_bytes(),
            boss_buf=(ext / "data/res/hackslash/hackslash_boss_config_5.01.05.cfg.bin").read_bytes(),
            item_buf=(ext / "data/res/item/item_config_0.03.46.cfg.bin").read_bytes(),
        )
        self.assertEqual(summary["missions"], 97)
        self.assertEqual(summary["ruins"], 14)
        self.assertEqual(summary["dungeons"], 48)
        self.assertEqual(summary["random_traps"], 107)
        self.assertEqual(summary["boss_phases"], 81)
        self.assertEqual(summary["bt_equipment"], 45)
        self.assertEqual(summary["bt_battle_items"], 59)
        hvars = busters_t.parse_hackslash_vars(
            (ext / "data/res/hackslash/hackslash_variable_config.cfg.bin").read_bytes()
        )
        self.assertEqual(len(hvars), 255)


if __name__ == "__main__":
    unittest.main()
