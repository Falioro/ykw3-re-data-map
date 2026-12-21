"""Inspecteur du mode Busters T (missions, donjons, pièges, commandes, techniques).

Python 3.10+ stdlib uniquement.
"""

from __future__ import annotations

import argparse
import json
import zlib
from pathlib import Path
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


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Inspecteur Busters T (missions, donjons, pièges, variables)")
    sub = p.add_subparsers(dest="cmd", required=True)
    p_sum = sub.add_parser("summary", help="Résume les effectifs Busters T depuis un dossier extrait")
    p_sum.add_argument("--dir", required=True, type=Path)
    args = p.parse_args(argv)
    if args.cmd == "summary":
        d = args.dir
        res = summarize_busters_t(
            mission_buf=(d / "data/res/hackslash/mission/mission_5.00.33.cfg.bin").read_bytes(),
            dungeon_buf=(d / "data/res/map/random/dungeon_5.00.43.cfg.bin").read_bytes(),
            placement_buf=(d / "data/res/map/random/placementpattern_5.00.38.cfg.bin").read_bytes(),
            boss_buf=(d / "data/res/hackslash/hackslash_boss_config_5.01.05.cfg.bin").read_bytes(),
            item_buf=(d / "data/res/item/item_config_0.03.46.cfg.bin").read_bytes(),
        )
        print(json.dumps(res, indent=2))
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
