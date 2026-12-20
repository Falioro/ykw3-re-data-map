"""Tests unitaires pour tools/battle_calc.py (combat 3×3 YKW3)."""

from __future__ import annotations

import os
import unittest
from pathlib import Path

from tools import battle_calc


class TestBattle3x3(unittest.TestCase):
    def test_clamp_hit_chance(self) -> None:
        self.assertEqual(battle_calc.clamp_hit_chance(-10.0), 5.0)
        self.assertEqual(battle_calc.clamp_hit_chance(75.0), 75.0)
        self.assertEqual(battle_calc.clamp_hit_chance(150.0), 98.0)

    def test_damage_modifiers_and_bounds(self) -> None:
        self.assertEqual(
            battle_calc.apply_damage_modifiers(100.0, elem_mult=battle_calc.ELEM_WEAK),
            125,
        )
        self.assertEqual(
            battle_calc.apply_damage_modifiers(100.0, elem_mult=battle_calc.ELEM_RESIST, is_guard=True),
            37,
        )
        self.assertEqual(
            battle_calc.apply_damage_modifiers(100.0, is_crit=True, variance_pct=110),
            165,
        )
        self.assertEqual(battle_calc.apply_damage_modifiers(0.1, is_guard=True), 1)
        with self.assertRaises(ValueError):
            battle_calc.apply_damage_modifiers(50.0, variance_pct=80)

    @unittest.skipUnless(os.environ.get("YKW3_DIR"), "YKW3_DIR not set")
    def test_real_battle_config_wait_and_field_effects(self) -> None:
        ext = Path(os.environ["YKW3_DIR"])
        bcfg = (ext / "data/res/battle/battle_config_0.03.08.cfg.bin").read_bytes()
        waits = battle_calc.parse_turn_wait_table(bcfg)
        self.assertEqual(len(waits), 94)
        self.assertGreater(waits[0][1], waits[-1][1])
        feffs = battle_calc.parse_field_effects(bcfg)
        self.assertEqual(len(feffs), 48)
        bvar = (ext / "data/res/battle/battle_variable_config_0.01.cfg.bin").read_bytes()
        vmap = battle_calc.parse_battle_variables(bvar)
        self.assertEqual(len(vmap), 227)


if __name__ == "__main__":
    unittest.main()
