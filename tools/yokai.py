"""Inspecteur Yo-kai, évolutions, légendaires, cercles, Originyan & auras (Phase 3).

Python 3.10+ stdlib uniquement.
"""

from __future__ import annotations

import zlib
from typing import Any

try:
    from . import cfgbin
except ImportError:
    import cfgbin  # type: ignore[no-redef]


def parse_tag_rows(buf: bytes, tag_name: str, *, with_strings: bool = True) -> list[list[Any]]:
    """Retourne les valeurs de chaque nœud correspondant à `tag_name`."""
    tcrc = zlib.crc32(tag_name.encode("ascii")) & 0xFFFFFFFF
    strings = cfgbin.read_string_table(buf) if with_strings else None
    rows: list[list[Any]] = []
    for off, crc, nf in cfgbin.walk_nodes(buf):
        if crc == tcrc:
            rows.append(cfgbin.node_values(buf, off, nf, strings))
    return rows


def summarize_yokai_tables(
    *,
    chara_base_buf: bytes,
    chara_param_buf: bytes,
    legend_buf: bytes,
    circle_buf: bytes,
    aura_buf: bytes,
) -> dict[str, int]:
    """Résume les effectifs vérifiés des tables principales de progression Yo-kai."""
    return {
        "yokai_base": len(parse_tag_rows(chara_base_buf, "CHARA_BASE_YOKAI_INFO", with_strings=False)),
        "chara_param": len(parse_tag_rows(chara_param_buf, "CHARA_PARAM_INFO", with_strings=False)),
        "evolutions": len(parse_tag_rows(chara_param_buf, "CHARA_EVOLVE_INFO", with_strings=False)),
        "friend_rates": len(parse_tag_rows(chara_param_buf, "CHARA_FRIEND_RATE_INFO", with_strings=False)),
        "legendaries": len(parse_tag_rows(legend_buf, "LEGEND_DATA_CONFIG", with_strings=False)),
        "circles": len(parse_tag_rows(circle_buf, "YOKAI_CIRCLE_INFO", with_strings=False)),
        "circle_members": len(parse_tag_rows(circle_buf, "YOKAI_CIRCLE_INFO_DATA", with_strings=False)),
        "auras": len(parse_tag_rows(aura_buf, "AURA_INFO", with_strings=False)),
    }


def compute_stat_linear(base_a: int, base_b: int, level: int, *, iv: int = 0) -> int:
    """Interpolation linéaire générique niveau `1..99` (outil d'estimation hors formule `.code`)."""
    if not (1 <= level <= 99):
        raise ValueError("level must be in 1..99")
    return base_a + ((base_b - base_a) * (level - 1)) // 98 + iv
