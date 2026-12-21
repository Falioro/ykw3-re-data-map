"""Inspecteur Yo-kai, évolutions, légendaires, cercles, Originyan & auras (Phase 3).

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

# Constantes prouvées dans work/code.bin (CTR-P-ALZP)
EXP_CURVE_COEFFS: tuple[float, ...] = (1.00, 0.80, 0.87, 0.94, 1.06, 1.13, 1.20)  # .ro 0x008A7868
SOUL_RANK_MULTS: tuple[float, ...] = (1.00, 1.08, 1.16, 1.24, 1.32, 1.40)  # .ro 0x008A7910 (E..S)


def exp_to_next_level(level: int, curve_type: int = 0) -> int:
    """EXP requise pour passer de `level - 1` à `level` (`0x003EFDF4..0x003EFEBC`, `1 < level <= 99`)."""
    if not (2 <= level <= 99):
        return 0
    if not (0 <= curve_type < len(EXP_CURVE_COEFFS)):
        raise ValueError(f"curve_type must be in 0..{len(EXP_CURVE_COEFFS) - 1}")
    k = EXP_CURVE_COEFFS[curve_type]
    return int(k * (level**3) - k * ((level - 1) ** 3))


def compute_stat_exact(
    base1: int,
    base99: int,
    level: int,
    *,
    iv1: int = 0,
    iv2: int = 0,
    flat: int = 0,
) -> int:
    """Formule exacte des 5 stats `Lv.1..99` prouvée à `0x003F08DC..0x003F0A00` (`1/98.0f`, `[1, 999]`)."""
    if not (1 <= level <= 99):
        raise ValueError("level must be in 1..99")
    val = int(base1 + (base99 - base1 + iv1) * ((level - 1) / 98.0) + iv2 + flat)
    return max(1, min(999, val))


def load_text_map(text_buf: bytes, tag: str = "NOUN_INFO") -> dict[int, str]:
    """Construit `{crc32_u32: nom}` depuis `chara_text_<lg>.cfg.bin` ou `item_text_<lg>.cfg.bin`."""
    tcrc = zlib.crc32(tag.encode("ascii")) & 0xFFFFFFFF
    strings = cfgbin.read_string_table(text_buf)
    out: dict[int, str] = {}
    for off, crc, nf in cfgbin.walk_nodes(text_buf):
        if crc != tcrc:
            continue
        v = cfgbin.node_values(text_buf, off, nf, strings)
        if len(v) >= 6 and isinstance(v[5], str):
            out[int(v[0]) & 0xFFFFFFFF] = v[5]
        elif len(v) >= 2 and isinstance(v[1], str):
            out[int(v[0]) & 0xFFFFFFFF] = v[1]
    return out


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


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Inspecteur & calculateur Yo-kai Watch 3 (stats, EXP, catalogues EN/FR/DE/ES/IT)")
    sub = p.add_subparsers(dest="cmd", required=True)

    p_sum = sub.add_parser("summary", help="Résume les effectifs Yo-kai depuis un dossier extrait")
    p_sum.add_argument("--dir", required=True, type=Path)

    p_cat = sub.add_parser("catalog", help="Exporte le catalogue CHARA_BASE_YOKAI_INFO (+ noms EN/FR/DE/ES/IT)")
    p_cat.add_argument("--dir", required=True, type=Path)
    p_cat.add_argument("--lang", choices=("en", "fr", "de", "es", "it"), default="en")
    p_cat.add_argument("--limit", type=int, default=0, help="Limiter le nombre d'entrées (0 = toutes)")
    p_cat.add_argument("--format", choices=("json", "md"), default="json")

    p_exp = sub.add_parser("exp", help="Calcule l'EXP requise pour un niveau (courbes 0..6, .ro 0x008A7868)")
    p_exp.add_argument("--level", required=True, type=int)
    p_exp.add_argument("--curve", type=int, default=0)

    p_st = sub.add_parser("stats", help="Calcule une stat exacte Lv.1..99 (0x003F08DC)")
    p_st.add_argument("--base1", required=True, type=int)
    p_st.add_argument("--base99", required=True, type=int)
    p_st.add_argument("--level", required=True, type=int)
    p_st.add_argument("--iv1", type=int, default=0)
    p_st.add_argument("--iv2", type=int, default=0)
    p_st.add_argument("--flat", type=int, default=0)

    args = p.parse_args(argv)
    if args.cmd == "exp":
        print(exp_to_next_level(args.level, args.curve))
        return 0
    if args.cmd == "stats":
        print(compute_stat_exact(args.base1, args.base99, args.level, iv1=args.iv1, iv2=args.iv2, flat=args.flat))
        return 0
    if args.cmd == "summary":
        d = args.dir
        res = summarize_yokai_tables(
            chara_base_buf=(d / "data/res/character/chara_base_0.03.25.cfg.bin").read_bytes(),
            chara_param_buf=(d / "data/res/character/chara_param_0.03.25.cfg.bin").read_bytes(),
            legend_buf=(d / "data/res/character/legend_config_0.01.cfg.bin").read_bytes(),
            circle_buf=(d / "data/res/character/yokai_circle_config_0.01s.cfg.bin").read_bytes(),
            aura_buf=(d / "data/res/aura/aura_config_0.03.19.cfg.bin").read_bytes(),
        )
        print(json.dumps(res, indent=2))
        return 0
    if args.cmd == "catalog":
        d = args.dir
        rows = parse_tag_rows((d / "data/res/character/chara_base_0.03.25.cfg.bin").read_bytes(), "CHARA_BASE_YOKAI_INFO", with_strings=False)
        text_path = d / f"data/res/text/chara_text_{args.lang}.cfg.bin"
        names = load_text_map(text_path.read_bytes()) if text_path.is_file() else {}
        items = []
        for idx, r in enumerate(rows[: args.limit] if args.limit > 0 else rows):
            cid = int(r[0]) & 0xFFFFFFFF
            name_crc = int(r[4]) & 0xFFFFFFFF if len(r) > 4 else 0
            tribe = int(r[11]) if len(r) > 11 else 0
            items.append({"index": idx, "id_crc32": f"0x{cid:08X}", "name": names.get(name_crc, ""), "tribe": tribe})
        if args.format == "json":
            print(json.dumps(items, indent=2, ensure_ascii=False))
        else:
            print("| # | ID CRC32 | Name | Tribe |\n|---:|---|---|---:|")
            for it in items:
                print(f"| {it['index']} | `{it['id_crc32']}` | {it['name']} | {it['tribe']} |")
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
