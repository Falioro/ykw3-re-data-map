"""Inspecteur mini-jeux, QR codes & mots de passe (Phase 5).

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


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Inspecteur mini-jeux, QR codes & mots de passe YKW3")
    sub = p.add_subparsers(dest="cmd", required=True)
    p_sum = sub.add_parser("summary", help="Résume les effectifs mini-jeux/QR/MDP depuis un dossier extrait")
    p_sum.add_argument("--dir", required=True, type=Path)
    args = p.parse_args(argv)
    if args.cmd == "summary":
        d = args.dir
        res = summarize_minigames(
            tunnel_buf=(d / "data/res/enen_tunnel/enen_tunnel_event.cfg.bin").read_bytes(),
            music_buf=(d / "data/res/music_game/music_game_0.03.38.cfg.bin").read_bytes(),
            lottery_buf=(d / "data/res/lottery/lottery_config_0.03.03.cfg.bin").read_bytes(),
            scratch_buf=(d / "data/res/scratch/scratch_config_0.03.21.cfg.bin").read_bytes(),
            qr_buf=(d / "data/res/qr/qr_config_0.01r.cfg.bin").read_bytes(),
            password_buf=(d / "data/res/password/password_config_0.05.05.cfg.bin").read_bytes(),
        )
        print(json.dumps(res, indent=2))
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
