"""Inspecteur mini-jeux, QR codes & mots de passe (Phase 5).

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


def summarize_minigames(
    *,
    tunnel_buf: bytes,
    music_buf: bytes,
    lottery_buf: bytes,
    scratch_buf: bytes,
    qr_buf: bytes,
    password_buf: bytes,
) -> dict[str, int]:
    return {
        "tunnel_events": _count_tag(tunnel_buf, "ENEN_TUNNEL_EVENT_PARAM"),
        "music_games": _count_tag(music_buf, "MUSIC_GAME_INFO"),
        "music_rewards": _count_tag(music_buf, "MUSIC_GAME_REWARD_ITEM"),
        "lottery_prizes": _count_tag(lottery_buf, "LOTTERY_INFO_RANK_PRIZE"),
        "scratch_prizes": _count_tag(scratch_buf, "SCRATCH_INFO_RANK_PRIZE"),
        "qr2_entries": _count_tag(qr_buf, "QR2_INFO"),
        "qr1_entries": _count_tag(qr_buf, "QR1_INFO"),
        "passwords": _count_tag(password_buf, "PASSWORD_INFO"),
    }
