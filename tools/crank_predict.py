"""Prédicteur Crank-a-kai (74 pièces BBQ + Granval) pour Yo-kai Watch 3 (EU).

Basé sur les preuves vérifiées dans `work/code.bin` (`CTR-P-ALZP`) :
- Chargement de l'état `Xorshift128` (`4 × uint32`) par pièce @ `0x00518700..0x00518774`
  via `0x007B28E4`, utilisant le PRNG `0x00779D48` / `0x00779E4C` / `0x00779E00`.
- Tables `capsule_machine_config_0.02h.cfg.bin` (`CPSL_MACHINE_INFO_DATA`, 147 lignes :
  72 Granval + 72 BBQ + 3 spéciaux) et `capsule_prize_config_0.02h.cfg.bin`
  (`CPSL_PRIZE_TABLE_INFO`, 270 pools ; `CPSL_PRIZE_TABLE_INFO_DATA`, 2 271 lots).
- Jointure vérifiée : `CPSL_MACHINE_INFO_DATA.field[4..7]` -> `CPSL_PRIZE_TABLE_INFO.field[0]`.

Python 3.10+ stdlib uniquement.
"""

from __future__ import annotations

import argparse
import json
import sys
import zlib
from pathlib import Path
from typing import Any

try:
    from . import capsule, cfgbin, yw_save
except ImportError:
    import capsule  # type: ignore[no-redef]
    import cfgbin  # type: ignore[no-redef]
    import yw_save  # type: ignore[no-redef]


class SaveXorshift128:
    """PRNG `Xorshift128` utilisé par Crank-a-kai (`0x00518700`) et `game1.yw` (`0x00779D48`)."""

    def __init__(self, state: tuple[int, int, int, int]) -> None:
        self.state = [x & 0xFFFFFFFF for x in state]

    @classmethod
    def from_seed(cls, seed: int) -> "SaveXorshift128":
        st = [0x6C078966, 0xDD5254A5, 0xB9523B81, 0x03DF95B3]
        if seed != 0:
            x = seed & 0xFFFFFFFF
            for i in range(3):
                x = (((x ^ (x >> 30)) * 0x6C078965) + (i + 1)) & 0xFFFFFFFF
                st[i] = x
        return cls((st[0], st[1], st[2], st[3]))

    def next_u32(self) -> int:
        s0, s1, s2, s3 = self.state
        t = (s0 ^ ((s0 << 11) & 0xFFFFFFFF)) & 0xFFFFFFFF
        t ^= t >> 8
        w = (s3 ^ (s3 >> 19) ^ t) & 0xFFFFFFFF
        self.state = [s1, s2, s3, w]
        return w

    def next_mod(self, modulus: int) -> int:
        val = self.next_u32()
        return val if modulus <= 0 else (val % modulus)


def load_machine_coins(machine_cfg: bytes) -> list[dict[str, Any]]:
    """Extrait les entrées `CPSL_MACHINE_INFO_DATA` (`147` lignes : BBQ + Granval + spéciaux)."""
    tcrc = zlib.crc32(b"CPSL_MACHINE_INFO_DATA") & 0xFFFFFFFF
    rows: list[dict[str, Any]] = []
    for idx, (off, crc, nf) in enumerate(cfgbin.walk_nodes(machine_cfg)):
        if crc != tcrc:
            continue
        v = cfgbin.node_values(machine_cfg, off, nf)
        rows.append(
            {
                "index": len(rows),
                "coin_crc32": int(v[0]) & 0xFFFFFFFF,
                "pool_ids": [int(v[i]) & 0xFFFFFFFF for i in range(4, min(8, len(v)))],
                "raw": v,
            }
        )
    return rows


def load_prize_pools(prize_cfg: bytes) -> dict[int, list[tuple[int, int]]]:
    """Charge `CPSL_PRIZE_TABLE_INFO` -> `[(prize_crc32, weight), ...]`."""
    t_pool = zlib.crc32(b"CPSL_PRIZE_TABLE_INFO") & 0xFFFFFFFF
    t_row = zlib.crc32(b"CPSL_PRIZE_TABLE_INFO_DATA") & 0xFFFFFFFF
    pools: dict[int, list[tuple[int, int]]] = {}
    cur_pool: int | None = None
    for off, crc, nf in cfgbin.walk_nodes(prize_cfg):
        if crc == t_pool:
            v = cfgbin.node_values(prize_cfg, off, nf)
            cur_pool = int(v[0]) & 0xFFFFFFFF
            pools.setdefault(cur_pool, [])
        elif crc == t_row and cur_pool is not None:
            v = cfgbin.node_values(prize_cfg, off, nf)
            prize_id = int(v[0]) & 0xFFFFFFFF
            weight = max(1, int(v[1])) if len(v) > 1 else 1
            pools[cur_pool].append((prize_id, weight))
    return pools


def predict_draws(
    pool_rows: list[tuple[int, int]],
    state: tuple[int, int, int, int],
    steps: int = 10,
) -> list[dict[str, int]]:
    """Simule `steps` tirages Crank-a-kai déterministes depuis un état `Xorshift128`."""
    rng = SaveXorshift128(state)
    total = sum(max(0, w) for _, w in pool_rows)
    if total <= 0:
        raise ValueError("Pool has zero total weight")
    out: list[dict[str, int]] = []
    for step in range(1, steps + 1):
        roll = rng.next_mod(total)
        prize = capsule.roll_weighted_prize(pool_rows, roll)
        out.append({"step": step, "roll": roll, "total_weight": total, "prize_id": prize})
    return out


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Prédicteur Crank-a-kai Yo-kai Watch 3 (74 pièces)")
    sub = p.add_subparsers(dest="cmd", required=True)

    p_list = sub.add_parser("list-coins", help="Liste les entrées machines/pièces depuis capsule_machine_config")
    p_list.add_argument("--machine-cfg", required=True, type=Path)
    p_list.add_argument("--json", action="store_true")

    p_pred = sub.add_parser("predict", help="Simule N tirages à partir d'une graine u32 ou d'un état 4×u32")
    p_pred.add_argument("--prize-cfg", required=True, type=Path)
    p_pred.add_argument("--pool-id", required=True, type=lambda s: int(s, 0))
    p_pred.add_argument("--seed", type=lambda s: int(s, 0), default=None)
    p_pred.add_argument("--state", nargs=4, type=lambda s: int(s, 0), default=None)
    p_pred.add_argument("--steps", type=int, default=10)
    p_pred.add_argument("--json", action="store_true")

    p_save = sub.add_parser("from-save", help="Inspecte la section 0x02 (Crank-a-kai / compteurs) d'une sauvegarde")
    p_save.add_argument("--head", required=True, type=Path)
    p_save.add_argument("--game", required=True, type=Path)
    p_save.add_argument("--json", action="store_true")
    return p


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    if args.cmd == "list-coins":
        rows = load_machine_coins(args.machine_cfg.read_bytes())
        if args.json:
            print(json.dumps(rows, indent=2))
        else:
            for r in rows:
                pools = ", ".join(f"0x{x:08X}" for x in r["pool_ids"])
                print(f"#{r['index']:03d} coin=0x{r['coin_crc32']:08X} pools=[{pools}]")
        return 0

    if args.cmd == "predict":
        pools = load_prize_pools(args.prize_cfg.read_bytes())
        pool_rows = pools.get(args.pool_id & 0xFFFFFFFF)
        if not pool_rows:
            print(f"Pool 0x{args.pool_id:08X} introuvable.", file=sys.stderr)
            return 2
        if args.state is not None:
            st = (args.state[0], args.state[1], args.state[2], args.state[3])
        else:
            st = tuple(SaveXorshift128.from_seed(args.seed or 0).state)  # type: ignore[assignment]
        draws = predict_draws(pool_rows, st, steps=args.steps)
        if args.json:
            print(json.dumps(draws, indent=2))
        else:
            for d in draws:
                print(f"#{d['step']:02d} roll={d['roll']}/{d['total_weight']} -> prize=0x{d['prize_id']:08X}")
        return 0

    if args.cmd == "from-save":
        head_plain = yw_save.decrypt_head_yw(args.head.read_bytes())
        game_plain = yw_save.decrypt_game_yw(args.game.read_bytes(), head_plain)
        secs = {s["id"]: s for s in yw_save.parse_save_sections(game_plain)}
        sec02 = secs.get(0x02)
        if not sec02:
            print("Section 0x02 introuvable dans game1.yw.", file=sys.stderr)
            return 2
        off = int(sec02["offset"]) + 8
        sz = int(sec02["size"])
        raw = game_plain[off : off + sz]
        info = {"section_id": "0x02", "size": sz, "hex": raw.hex(" ")}
        if args.json:
            print(json.dumps(info, indent=2))
        else:
            print(f"Section 0x02 ({sz} B): {info['hex']}")
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
