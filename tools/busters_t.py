"""Inspecteur du mode Busters T (missions, donjons, pièges, commandes, techniques).

Python 3.10+ stdlib uniquement.
"""

from __future__ import annotations

import zlib
from typing import Any

try:
    from . import cfgbin
except ImportError:
    import cfgbin  # type: ignore[no-redef]


def _count_tag(buf: bytes, tag_name: str) -> int:
    tcrc = zlib.crc32(tag_name.encode("ascii")) & 0xFFFFFFFF
    return sum(1 for _, crc, _ in cfgbin.walk_nodes(buf) if crc == tcrc)


def summarize_busters_t(
    *,
    mission_buf: bytes,
    dungeon_buf: bytes,
    placement_buf: bytes,
    boss_buf: bytes,
    item_buf: bytes,
) -> dict[str, int]:
    """Résume les effectifs vérifiés des tables Busters T."""
    return {
        "missions": _count_tag(mission_buf, "MISSION_CONFIG_INFO"),
        "ruins": _count_tag(mission_buf, "MISSION_RUINS_INFO"),
        "infinite_orders": _count_tag(mission_buf, "INFINITE_ORDER_ITEM"),
        "dungeons": _count_tag(dungeon_buf, "RANDOMMAP_DUNGEON_CONFIG"),
        "random_items": _count_tag(placement_buf, "RANDOMMAP_ITEM_INFO"),
        "random_traps": _count_tag(placement_buf, "RANDOMMAP_TRAP_INFO"),
        "boss_phases": _count_tag(boss_buf, "BOSS_PHASE_INFO_PAHSE"),
        "bt_equipment": _count_tag(item_buf, "ITEM_HACKSLASH_EQUIPMENT"),
        "bt_battle_items": _count_tag(item_buf, "ITEM_HACKSLASH_BATTLE"),
    }


def parse_hackslash_vars(buf: bytes) -> dict[int, float]:
    tcrc = zlib.crc32(b"VALUE_INFO") & 0xFFFFFFFF
    out: dict[int, float] = {}
    for off, crc, nf in cfgbin.walk_nodes(buf):
        if crc == tcrc:
            v = cfgbin.node_values(buf, off, nf)
            out[int(v[0]) & 0xFFFFFFFF] = float(v[1])
    return out
