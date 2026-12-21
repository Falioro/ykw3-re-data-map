"""Inspecteur monde, météo, quêtes, créatures & trophées (Phase 5).

Python 3.10+ stdlib uniquement.
"""

from __future__ import annotations

import argparse
import json
import zlib
from pathlib import Path

try:
    from . import cfgbin
except ImportError:
    import cfgbin  # type: ignore[no-redef]


def _count_tag(buf: bytes, tag: str) -> int:
    tcrc = zlib.crc32(tag.encode("ascii")) & 0xFFFFFFFF
    return sum(1 for _, crc, _ in cfgbin.walk_nodes(buf) if crc == tcrc)


def summarize_world(
    *,
    map_buf: bytes,
    quest_buf: bytes,
    creature_buf: bytes,
    trophy_buf: bytes,
    weather_buf: bytes,
) -> dict[str, int]:
    return {
        "maps": _count_tag(map_buf, "MAP_INFO"),
        "quests": _count_tag(quest_buf, "QUEST_CONFIG"),
        "quest_phases": _count_tag(quest_buf, "QUEST_PHASE"),
        "creatures": _count_tag(creature_buf, "CREATURE_DICTIONARY_INFO"),
        "trophies": _count_tag(trophy_buf, "TROPHY_INFO"),
        "weather_schedules": _count_tag(weather_buf, "WEATHER_SCHEDULE_INFO_DATA"),
    }


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Inspecteur monde, météo, quêtes, créatures & trophées YKW3")
    sub = p.add_subparsers(dest="cmd", required=True)
    p_sum = sub.add_parser("summary", help="Résume les effectifs monde/quêtes/météo depuis un dossier extrait")
    p_sum.add_argument("--dir", required=True, type=Path)
    args = p.parse_args(argv)
    if args.cmd == "summary":
        d = args.dir
        res = summarize_world(
            map_buf=(d / "data/res/map/map_config.cfg.bin").read_bytes(),
            quest_buf=(d / "data/res/quest/quest_config_0.03.09.cfg.bin").read_bytes(),
            creature_buf=(d / "data/res/item/creature_dictionary.cfg.bin").read_bytes(),
            trophy_buf=(d / "data/res/sys/trophy_config_0.01.cfg.bin").read_bytes(),
            weather_buf=(d / "data/res/weather/weather_schedule_0.01.cfg.bin").read_bytes(),
        )
        print(json.dumps(res, indent=2))
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
