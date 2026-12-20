"""Calculateur et inspecteur pour les formules de combat 3×3 de Yo-kai Watch 3 (EU).

Basé sur les constantes vérifiées dans `work/code.bin` (`CTR-P-ALZP`) et
`battle_config_0.03.08.cfg.bin` / `battle_variable_config_0.01.cfg.bin` :
- Multiplicateurs élémentaires (`0x0068FD3C..0x0068FD44`, `0x0069C948..0x0069C950`) : `1.25 / 1.0 / 0.75`.
- Garde (`0x0068FEDC`) : `0.5`.
- Précision (`0x0069078C..0x00690798`) : clamp `[5.0, 98.0]` %.
- Variance aléatoire (`0x00691D5C..0x00691D60`) : `[90, 110]` %.

Python 3.10+ stdlib uniquement.
"""

from __future__ import annotations

import zlib
from typing import Any

try:
    from . import cfgbin
except ImportError:
    import cfgbin  # type: ignore[no-redef]

ELEM_WEAK = 1.25
ELEM_NEUTRAL = 1.0
ELEM_RESIST = 0.75
GUARD_MULT = 0.5
CRIT_MULT = 1.5
HIT_MIN_PCT = 5.0
HIT_MAX_PCT = 98.0
VAR_MIN_PCT = 90
VAR_MAX_PCT = 110


def clamp_hit_chance(pct: float) -> float:
    """Borne la précision entre `5.0 %` et `98.0 %` (constantes `0x0069078C..0x00690798`)."""
    return max(HIT_MIN_PCT, min(HIT_MAX_PCT, pct))


def apply_damage_modifiers(
    base_damage: float,
    *,
    elem_mult: float = ELEM_NEUTRAL,
    is_guard: bool = False,
    is_crit: bool = False,
    variance_pct: int = 100,
) -> int:
    """Applique élément, critique, garde et variance `90..110 %` (plancher `1`)."""
    if not (VAR_MIN_PCT <= variance_pct <= VAR_MAX_PCT):
        raise ValueError(f"variance_pct must be in [{VAR_MIN_PCT}, {VAR_MAX_PCT}]")
    dmg = float(base_damage) * elem_mult
    if is_crit:
        dmg *= CRIT_MULT
    if is_guard:
        dmg *= GUARD_MULT
    dmg *= variance_pct / 100.0
    return max(1, int(dmg))


def parse_turn_wait_table(buf: bytes) -> list[tuple[int, int, int, int]]:
    """Extrait `BTL_TURN_WAIT_TIME_INFO` -> `[(speed, w0, w1, w2), ...]`."""
    tcrc = zlib.crc32(b"BTL_TURN_WAIT_TIME_INFO") & 0xFFFFFFFF
    rows: list[tuple[int, int, int, int]] = []
    for off, crc, nf in cfgbin.walk_nodes(buf):
        if crc == tcrc:
            v = cfgbin.node_values(buf, off, nf)
            rows.append((int(v[0]), int(v[1]), int(v[2]), int(v[3])))
    return rows


def parse_field_effects(buf: bytes) -> list[dict[str, Any]]:
    """Extrait `BTL_FIELD_EFF_INFO` (effets de cases / pièges de la grille 3×3)."""
    strings = cfgbin.read_string_table(buf)
    tcrc = zlib.crc32(b"BTL_FIELD_EFF_INFO") & 0xFFFFFFFF
    out: list[dict[str, Any]] = []
    for off, crc, nf in cfgbin.walk_nodes(buf):
        if crc == tcrc:
            v = cfgbin.node_values(buf, off, nf, strings)
            out.append({"crc32": v[0], "id": v[1], "raw": v})
    return out


def parse_battle_variables(buf: bytes) -> dict[int, float]:
    """Extrait `VALUE_INFO` depuis `battle_variable_config_0.01.cfg.bin` -> `{crc32_u32: float}`."""
    tcrc = zlib.crc32(b"VALUE_INFO") & 0xFFFFFFFF
    out: dict[int, float] = {}
    for off, crc, nf in cfgbin.walk_nodes(buf):
        if crc == tcrc:
            v = cfgbin.node_values(buf, off, nf)
            out[int(v[0]) & 0xFFFFFFFF] = float(v[1])
    return out
