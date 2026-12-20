"""Générateur/résumeur de catalogues objets, équipements, boutiques & fusions (Phase 6).

Python 3.10+ stdlib uniquement.
"""

from __future__ import annotations

import zlib
from pathlib import Path
from typing import Any

try:
    from . import cfgbin
except ImportError:
    import cfgbin  # type: ignore[no-redef]


def _count_tag(buf: bytes, tag: str) -> int:
    tcrc = zlib.crc32(tag.encode("ascii")) & 0xFFFFFFFF
    return sum(1 for _, crc, _ in cfgbin.walk_nodes(buf) if crc == tcrc)


def summarize_items_and_shops(
    *,
    item_buf: bytes,
    combine_buf: bytes,
    shoplist_buf: bytes,
    another_shop_buf: bytes,
    dictionary_buf: bytes,
) -> dict[str, int]:
    """Résume les effectifs vérifiés des objets, âmes, fusions, boutiques & médaillier."""
    return {
        "souls": _count_tag(item_buf, "ITEM_SOUL"),
        "consume": _count_tag(item_buf, "ITEM_CONSUME"),
        "creatures": _count_tag(item_buf, "ITEM_CREATURE"),
        "important": _count_tag(item_buf, "ITEM_IMPORTANT"),
        "flag_manage": _count_tag(item_buf, "ITEM_FLAG_MANAGE"),
        "equipment": _count_tag(item_buf, "ITEM_EQUIPMENT"),
        "bt_battle": _count_tag(item_buf, "ITEM_HACKSLASH_BATTLE"),
        "bt_equipment": _count_tag(item_buf, "ITEM_HACKSLASH_EQUIPMENT"),
        "hidden_treasure": _count_tag(item_buf, "ITEM_HIDDEN_TREASURE"),
        "combines": _count_tag(combine_buf, "COMBINE_INFO"),
        "shops": _count_tag(shoplist_buf, "SHOP_LIST_INFO"),
        "another_shop_items": _count_tag(another_shop_buf, "SHOP_ITEM"),
        "dictionary_entries": _count_tag(dictionary_buf, "DICTIONARY_PARAM"),
        "dictionary_legends": _count_tag(dictionary_buf, "LEGEND_DATA_CONFIG"),
    }


def list_shop_files(extracted_dir: Path) -> list[Path]:
    """Liste tous les fichiers `shop_shp*.cfg.bin` présents dans un dump extrait."""
    return sorted((extracted_dir / "data/res/shop").glob("shop_shp*.cfg.bin"))
