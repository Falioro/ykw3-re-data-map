"""Tests unitaires pour tools/world_events.py, tools/minigames.py et tools/yw_save.py."""

from __future__ import annotations

import os
import unittest
from pathlib import Path

from tools import minigames, world_events, yw_save


class TestWorldMinigamesSave(unittest.TestCase):
    def test_inspect_save_header_synthetic(self) -> None:
        buf = b"\x01\x00\x00\x00" + b"\x02\x00\x00\x00" + b"\x03\x00\x00\x00" + b"\x04\x00\x00\x00"
        info = yw_save.inspect_save_header(buf)
        self.assertEqual(info["size"], 16)
        self.assertEqual(info["word0"], 1)
        self.assertEqual(info["crc32"], yw_save.crc32_ieee(buf))

    @unittest.skipUnless(os.environ.get("YKW3_DIR"), "YKW3_DIR not set")
    def test_real_phase5_counts(self) -> None:
        ext = Path(os.environ["YKW3_DIR"])
        w = world_events.summarize_world(
            map_buf=(ext / "data/res/map/map_config.cfg.bin").read_bytes(),
            quest_buf=(ext / "data/res/quest/quest_config_0.03.09.cfg.bin").read_bytes(),
            creature_buf=(ext / "data/res/item/creature_dictionary.cfg.bin").read_bytes(),
            trophy_buf=(ext / "data/res/sys/trophy_config_0.01.cfg.bin").read_bytes(),
            weather_buf=(ext / "data/res/weather/weather_schedule_0.01.cfg.bin").read_bytes(),
        )
        self.assertEqual(w["maps"], 795)
        self.assertEqual(w["quests"], 141)
        self.assertEqual(w["creatures"], 242)
        self.assertEqual(w["trophies"], 75)

        m = minigames.summarize_minigames(
            tunnel_buf=(ext / "data/res/enen_tunnel/enen_tunnel_event.cfg.bin").read_bytes(),
            music_buf=(ext / "data/res/music_game/music_game_0.03.38.cfg.bin").read_bytes(),
            lottery_buf=(ext / "data/res/lottery/lottery_config_0.03.03.cfg.bin").read_bytes(),
            scratch_buf=(ext / "data/res/scratch/scratch_config_0.03.21.cfg.bin").read_bytes(),
            qr_buf=(ext / "data/res/qr/qr_config_0.01r.cfg.bin").read_bytes(),
            password_buf=(ext / "data/res/password/password_config_0.05.05.cfg.bin").read_bytes(),
        )
        self.assertEqual(m["tunnel_events"], 97)
        self.assertEqual(m["music_games"], 34)
        self.assertEqual(m["qr2_entries"], 2228)
        self.assertEqual(m["passwords"], 59)


if __name__ == "__main__":
    unittest.main()
