"""Inspecteur monde, météo, quêtes, créatures & trophées (Phase 5).

Python 3.10+ stdlib uniquement.
"""

from __future__ import annotations

import zlib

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
