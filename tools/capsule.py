"""Inspecteur Crank-a-kai / Roue des Rêves (`capsule_machine_config`, `capsule_prize_config`).

Tables vérifiées sur `yw_a.fa` (`CTR-P-ALZP`) :
- `capsule_machine_config_0.02h.cfg.bin` : `CPSL_MACHINE_INFO_DATA` (`147×48=7 056`),
  `CPSL_GET_AURA_DATA` (`6×20=120`), `CPSL_ROULETTE_PATTERN_INFO` (`4×112=448`),
  `CPSL_MACHINE_INFO` (`5×16=80`).
- `capsule_prize_config_0.02h.cfg.bin` : `CPSL_PRIZE_TABLE_INFO_DATA` (`2 271×32=72 672`),
  `CPSL_PRIZE_INFO` (`449×48=21 552`), `CPSL_LOT_RANK_RATE_INFO_DATA` (`15×16=240`).

Python 3.10+ stdlib uniquement.
"""

from __future__ import annotations

import zlib
from collections import defaultdict
from typing import Any

try:
    from . import cfgbin
except ImportError:
    import cfgbin  # type: ignore[no-redef]


def parse_machines(buf: bytes) -> dict[str, Any]:
    """Extrait les machines Crank-a-kai, motifs de roulette et auras."""
    strings = cfgbin.read_string_table(buf)
    t_machine = zlib.crc32(b"CPSL_MACHINE_INFO") & 0xFFFFFFFF
    t_data = zlib.crc32(b"CPSL_MACHINE_INFO_DATA") & 0xFFFFFFFF
    t_aura = zlib.crc32(b"CPSL_GET_AURA_DATA") & 0xFFFFFFFF
    t_roulette = zlib.crc32(b"CPSL_ROULETTE_PATTERN_INFO") & 0xFFFFFFFF

    machines: list[list[Any]] = []
    entries: list[list[Any]] = []
    auras: list[list[Any]] = []
    roulette: list[list[Any]] = []

    for off, crc, nf in cfgbin.walk_nodes(buf):
        vals = cfgbin.node_values(buf, off, nf, strings)
        if crc == t_machine:
            machines.append(vals)
        elif crc == t_data:
            entries.append(vals)
        elif crc == t_aura:
            auras.append(vals)
        elif crc == t_roulette:
            roulette.append(vals)

    return {
        "machine_count": len(machines),
        "machine_entry_count": len(entries),
        "aura_count": len(auras),
        "roulette_pattern_count": len(roulette),
        "machines": machines,
        "entries": entries,
        "auras": auras,
        "roulette": roulette,
    }


def parse_prizes(buf: bytes) -> dict[str, Any]:
    """Extrait les tables de lots, lots individuels et taux de rang."""
    strings = cfgbin.read_string_table(buf)
    t_tbl = zlib.crc32(b"CPSL_PRIZE_TABLE_INFO") & 0xFFFFFFFF
    t_row = zlib.crc32(b"CPSL_PRIZE_TABLE_INFO_DATA") & 0xFFFFFFFF
    t_prize = zlib.crc32(b"CPSL_PRIZE_INFO") & 0xFFFFFFFF
    t_rank = zlib.crc32(b"CPSL_LOT_RANK_RATE_INFO_DATA") & 0xFFFFFFFF

    tables: list[list[Any]] = []
    rows_by_table: dict[int, list[list[Any]]] = defaultdict(list)
    prizes: list[list[Any]] = []
    rank_rates: list[list[Any]] = []

    cur_tbl_idx = -1
    for off, crc, nf in cfgbin.walk_nodes(buf):
        vals = cfgbin.node_values(buf, off, nf, strings)
        if crc == t_tbl:
            cur_tbl_idx = len(tables)
            tables.append(vals)
        elif crc == t_row:
            rows_by_table[cur_tbl_idx].append(vals)
        elif crc == t_prize:
            prizes.append(vals)
        elif crc == t_rank:
            rank_rates.append(vals)

    return {
        "table_count": len(tables),
        "row_count": sum(len(v) for v in rows_by_table.values()),
        "prize_count": len(prizes),
        "rank_rate_count": len(rank_rates),
        "tables": tables,
        "rows_by_table": dict(rows_by_table),
        "prizes": prizes,
        "rank_rates": rank_rates,
    }


def roll_weighted_prize(rows: list[tuple[int, int]], rng_value: int) -> int:
    """Tire un lot pondéré déterministe à partir d'une liste `(prize_id, weight)`."""
    total = sum(w for _, w in rows if w > 0)
    if total <= 0:
        raise ValueError("total weight must be > 0")
    target = rng_value % total
    acc = 0
    for pid, w in rows:
        if w <= 0:
            continue
        acc += w
        if target < acc:
            return pid
    return rows[-1][0]
