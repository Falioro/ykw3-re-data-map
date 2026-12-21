"""Validateur lecture seule des tables `.cfg.bin` extraites contre `data/tables.json`.

Vérifie pour chaque table déclarée :
- taille totale du fichier,
- pied T2b (`01 74 32 62` à `-0x10`) et encodage (`buf[-0x0A]`),
- en-tête (`nodes`, `string_table_offset`, `string_table_size`),
- alignement exact `walk_end + node_walk_gap_bytes == string_table_offset`,
- par tag : `count`, `(fields, stride)`, et **`count * stride == section_size`**,
- invariants déclarés (`tag_count_sum`, `tag_count_equal`, `field_sum_in`,
  `field_range`, `ref_exists`).

Python 3.10+ stdlib uniquement.
"""

from __future__ import annotations

import argparse
import json
import zlib
from collections import defaultdict
from pathlib import Path
from typing import Any

try:
    from . import cfgbin
except ImportError:  # Exécution directe : python tools/validate.py
    import cfgbin  # type: ignore[no-redef]


def _resolve_file(base_dir: Path, entry: dict[str, Any]) -> Path | None:
    """Résout le fichier `.cfg.bin` dans `base_dir` (chemin relatif archive ou plat)."""
    archive_path = entry.get("archive_path", "")
    archive_name = entry.get("archive", "")
    stem = Path(archive_name).stem if archive_name else ""
    candidates = [
        base_dir / archive_path if archive_path else None,
        (base_dir / stem / archive_path) if (stem and archive_path) else None,
        base_dir / entry["file"],
    ]
    for cand in candidates:
        if cand is not None and cand.is_file():
            return cand
    return None


def _parse_node_list(buf: bytes) -> tuple[list[dict[str, Any]], int]:
    """Parse tous les nœuds T2b d'un buffer et retourne `(nodes, walk_end)`."""
    raw_nodes, walk_end = cfgbin.walk_nodes_with_end(buf)
    strings = cfgbin.read_string_table(buf)
    parsed: list[dict[str, Any]] = []
    for off, crc, nf in raw_nodes:
        parsed.append(
            {
                "offset": off,
                "size": cfgbin.node_size(nf),
                "crc32": crc,
                "fields": nf,
                "values": cfgbin.node_values(buf, off, nf, strings),
                "types": cfgbin.node_field_types(buf, off, nf),
            }
        )
    return parsed, walk_end


def _tag_crc(tag_name: str) -> int:
    if tag_name.startswith(("0x", "0X")):
        return int(tag_name, 16) & 0xFFFFFFFF
    return zlib.crc32(tag_name.encode("ascii")) & 0xFFFFFFFF


def validate_table(
    buf: bytes,
    spec: dict[str, Any],
    all_parsed: dict[str, tuple[bytes, list[dict[str, Any]]]] | None = None,
) -> list[str]:
    """Valide une table T2b en mémoire contre son entrée `data/tables.json`."""
    errors: list[str] = []
    name = spec.get("file", "<unknown>")

    if "size" in spec and spec["size"] is not None:
        if len(buf) != int(spec["size"]):
            errors.append(f"{name}: size {len(buf)} != spec {spec['size']}")
            return errors

    if not cfgbin.has_footer(buf):
        errors.append(f"{name}: missing T2b footer (01 74 32 62 at -0x10)")
        return errors

    enc = cfgbin.footer_encoding(buf)
    if enc != spec["encoding"]:
        errors.append(f"{name}: encoding {enc!r} != spec {spec['encoding']!r}")

    hdr = cfgbin.parse_header(buf)
    if hdr.nodes != int(spec["nodes"]):
        errors.append(f"{name}: nodes {hdr.nodes} != spec {spec['nodes']}")

    if "string_table_offset" in spec and spec["string_table_offset"] is not None:
        spec_str_off = (
            int(spec["string_table_offset"], 16)
            if isinstance(spec["string_table_offset"], str)
            else int(spec["string_table_offset"])
        )
        if hdr.string_table_offset != spec_str_off:
            errors.append(
                f"{name}: string_table_offset 0x{hdr.string_table_offset:X} != spec 0x{spec_str_off:X}"
            )

    spec_str_sz = int(spec.get("string_table_size", hdr.string_table_size))
    if hdr.string_table_size != spec_str_sz:
        errors.append(
            f"{name}: string_table_size {hdr.string_table_size} != spec {spec_str_sz}"
        )

    if all_parsed and name in all_parsed:
        nodes = all_parsed[name][1]
        _, walk_end = cfgbin.walk_nodes_with_end(buf)
    else:
        nodes, walk_end = _parse_node_list(buf)

    gap = hdr.string_table_offset - walk_end
    spec_gap = int(spec.get("node_walk_gap_bytes", gap))
    if gap != spec_gap:
        errors.append(f"{name}: node_walk_gap_bytes {gap} != spec {spec_gap}")
    if gap < 0 or gap >= 16:
        errors.append(f"{name}: invalid alignment gap {gap} bytes")

    by_crc: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for node in nodes:
        by_crc[node["crc32"]].append(node)

    for tag_name, tag_spec in spec.get("tags", {}).items():
        tcrc = _tag_crc(str(tag_name))
        found = by_crc.get(tcrc, [])
        exp_count = int(tag_spec["count"])
        if len(found) != exp_count:
            errors.append(f"{name}[{tag_name}]: count {len(found)} != spec {exp_count}")
            continue
        if exp_count == 0:
            continue

        exp_fields = int(tag_spec["fields"]) if "fields" in tag_spec else -1
        if exp_fields >= 0:
            bad_fields = {n["fields"] for n in found if n["fields"] != exp_fields}
            if bad_fields:
                errors.append(
                    f"{name}[{tag_name}]: unexpected field counts {sorted(bad_fields)} != {exp_fields}"
                )

        if "stride" in tag_spec and tag_spec["stride"] is not None:
            exp_stride = int(tag_spec["stride"])
            if exp_stride >= 0:
                bad_sizes = {n["size"] for n in found if n["size"] != exp_stride}
                if bad_sizes:
                    errors.append(
                        f"{name}[{tag_name}]: unexpected node sizes {sorted(bad_sizes)} != {exp_stride}"
                    )
                if "section_size" in tag_spec:
                    exp_sec = int(tag_spec["section_size"])
                    total_sec = sum(n["size"] for n in found)
                    if total_sec != exp_sec:
                        errors.append(
                            f"{name}[{tag_name}]: sum(size) {total_sec} != section_size {exp_sec}"
                        )
                    if tag_spec.get("exact_product", True) and exp_count * exp_stride != exp_sec:
                        errors.append(
                            f"{name}[{tag_name}]: count*stride "
                            f"({exp_count}*{exp_stride}={exp_count * exp_stride}) != section_size {exp_sec}"
                        )
                if tag_spec.get("contiguous", False) and exp_count > 1:
                    for i in range(1, len(found)):
                        prev_end = found[i - 1]["offset"] + found[i - 1]["size"]
                        if found[i]["offset"] != prev_end:
                            errors.append(
                                f"{name}[{tag_name}]: non-contiguous at idx {i} "
                                f"(0x{found[i]['offset']:X} != 0x{prev_end:X})"
                            )
                            break

    for inv in spec.get("invariants", []):
        inv_type = inv.get("type")
        if inv_type == "tag_count_sum":
            tgt = str(inv["target"])
            parts_sum = sum(len(by_crc.get(_tag_crc(str(p)), [])) for p in inv["parts"])
            tgt_count = len(by_crc.get(_tag_crc(tgt), []))
            if tgt_count != parts_sum:
                errors.append(
                    f"{name}: invariant tag_count_sum {tgt} ({tgt_count}) != "
                    f"sum({inv['parts']}) ({parts_sum})"
                )

        elif inv_type == "tag_count_equal":
            a_tag = str(inv["tag"])
            b_file = str(inv.get("other_file", name))
            b_tag = str(inv["other_tag"])
            a_cnt = len(by_crc.get(_tag_crc(a_tag), []))
            if b_file == name:
                b_cnt = len(by_crc.get(_tag_crc(b_tag), []))
                if a_cnt != b_cnt:
                    errors.append(
                        f"{name}: invariant tag_count_equal {a_tag} ({a_cnt}) != {b_tag} ({b_cnt})"
                    )
            elif all_parsed and b_file in all_parsed:
                bcrc = _tag_crc(b_tag)
                b_cnt = sum(1 for n in all_parsed[b_file][1] if n["crc32"] == bcrc)
                if a_cnt != b_cnt:
                    errors.append(
                        f"{name}: invariant tag_count_equal {a_tag} ({a_cnt}) != "
                        f"{b_file}:{b_tag} ({b_cnt})"
                    )

        elif inv_type == "field_range":
            tag = str(inv["tag"])
            fi = int(inv["field_index"])
            lo = inv.get("min")
            hi = inv.get("max")
            for n in by_crc.get(_tag_crc(tag), []):
                if fi >= len(n["values"]):
                    errors.append(f"{name}[{tag}]: field_index {fi} out of range")
                    break
                val = n["values"][fi]
                if not isinstance(val, (int, float)):
                    errors.append(f"{name}[{tag}]: field[{fi}] is non-numeric ({val!r})")
                    break
                if lo is not None and val < lo:
                    errors.append(f"{name}[{tag}]: field[{fi}]={val} < min {lo}")
                    break
                if hi is not None and val > hi:
                    errors.append(f"{name}[{tag}]: field[{fi}]={val} > max {hi}")
                    break

        elif inv_type == "field_sum_in":
            tag = str(inv["tag"])
            indices = [int(i) for i in inv["field_indices"]]
            allowed = set(inv["allowed"])
            total = sum(
                n["values"][fi]
                for n in by_crc.get(_tag_crc(tag), [])
                for fi in indices
                if fi < len(n["values"]) and isinstance(n["values"][fi], (int, float))
            )
            if total not in allowed:
                errors.append(f"{name}[{tag}]: field_sum_in {total} not in {sorted(allowed)}")

        elif inv_type == "ref_exists":
            tag = str(inv["tag"])
            fi = int(inv["field_index"])
            ref_file = str(inv.get("ref_file", name))
            ref_tag = str(inv["ref_tag"])
            ref_fi = int(inv.get("ref_field_index", 0))
            if ref_file == name:
                ref_list = by_crc.get(_tag_crc(ref_tag), [])
            elif all_parsed and ref_file in all_parsed:
                rcrc = _tag_crc(ref_tag)
                ref_list = [n for n in all_parsed[ref_file][1] if n["crc32"] == rcrc]
            else:
                continue
            ref_vals = {r["values"][ref_fi] for r in ref_list if ref_fi < len(r["values"])}
            ignore = set(inv.get("ignore_values", [0, -1]))
            for n in by_crc.get(_tag_crc(tag), []):
                if fi < len(n["values"]):
                    v = n["values"][fi]
                    if v not in ignore and v not in ref_vals:
                        errors.append(
                            f"{name}[{tag}]: field[{fi}]={v} missing in {ref_file}:{ref_tag}[{ref_fi}]"
                        )
                        break

    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate extracted YKW3 .cfg.bin tables against data/tables.json"
    )
    parser.add_argument("--dir", required=True, type=Path, help="Directory with extracted .cfg.bin files")
    parser.add_argument(
        "--spec",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "data" / "tables.json",
        help="Path to tables.json",
    )
    parser.add_argument("--phase", type=int, default=None, help="Only validate tables of this phase")
    parser.add_argument(
        "--lang",
        choices=("en", "fr", "de", "es", "it"),
        default="en",
        help="Localization suffix for yw_lg_<lang>.fa tables",
    )
    parser.add_argument("--strict", action="store_true", help="Fail if any table in scope is missing")
    args = parser.parse_args(argv)

    spec_data = json.loads(args.spec.read_text(encoding="utf-8"))
    raw_tables = spec_data.get("tables", [])
    if args.phase is not None:
        raw_tables = [t for t in raw_tables if t.get("phase") == args.phase]
    tables: list[dict[str, Any]] = []
    for t in raw_tables:
        if args.lang != "en" and t.get("archive") == "yw_lg_en.fa":
            tc = dict(t)
            tc["archive"] = f"yw_lg_{args.lang}.fa"
            tc["file"] = t["file"].replace("_en.cfg.bin", f"_{args.lang}.cfg.bin")
            tc["archive_path"] = t["archive_path"].replace("_en.cfg.bin", f"_{args.lang}.cfg.bin")
            # Translated strings differ in byte length between languages; keep structural tag checks.
            tc.pop("size", None)
            tc.pop("string_table_offset", None)
            tc.pop("string_table_size", None)
            tc.pop("node_walk_gap_bytes", None)
            tables.append(tc)
        else:
            tables.append(t)

    loaded: dict[str, tuple[bytes, list[dict[str, Any]]]] = {}
    resolved: dict[str, Path | None] = {}
    for entry in tables:
        p = _resolve_file(args.dir, entry)
        resolved[entry["file"]] = p
        if p is not None:
            buf = p.read_bytes()
            nodes, _ = _parse_node_list(buf)
            loaded[entry["file"]] = (buf, nodes)

    passed = 0
    skipped = 0
    failed = 0
    for entry in tables:
        fname = entry["file"]
        p = resolved[fname]
        if p is None:
            if args.strict:
                print(f"[FAIL] {fname}: missing in {args.dir}")
                failed += 1
            else:
                print(f"[skip] {fname}")
                skipped += 1
            continue
        buf = loaded[fname][0]
        errs = validate_table(buf, entry, loaded)
        if errs:
            for e in errs:
                print(f"[FAIL] {e}")
            failed += 1
        else:
            print(f"[ OK ] {fname} ({len(buf):,} B, {entry['nodes']} nodes)")
            passed += 1

    print(f"Summary: {passed} passed, {skipped} skipped, {failed} failed (total {len(tables)})")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
