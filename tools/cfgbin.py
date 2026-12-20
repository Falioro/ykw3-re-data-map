"""Format sniffer and Level-5 T2b CfgBin parser for Yo-kai Watch 3.

Supports format sniffing (`t2b-32`, `t2b-64`, `rdbn`, `compressed`, `unknown`),
T2b header/footer verification (`01 74 32 62` at `-0x10`), node walking with
exact alignment-gap tracking (`walk_end + node_walk_gap_bytes == string_table_offset`),
Key Table CRC32 verification, CP932/UTF-8 string decoding, and per-tag stride/section
invariant checking (`count * stride == section_size`).

Python 3.10+ stdlib only.
"""

from __future__ import annotations

import argparse
import struct
import sys
import zlib
from dataclasses import dataclass
from typing import Iterator

HEADER_SIZE = 0x10
FULL_HEADER_SIZE = 0x1C
DESCRIPTOR_AT = 4
FOOTER_MAGIC = 0x62327401  # 01 74 32 62 ("t2b")


class CfgBinError(ValueError):
    """Buffer violates CfgBin / T2b format invariants."""


@dataclass(frozen=True)
class Header:
    nodes: int
    string_table_offset: int
    string_table_size: int
    string_count: int


def u32(buf: bytes, offset: int) -> int:
    if offset < 0 or offset + 4 > len(buf):
        raise CfgBinError(
            f"u32 read at 0x{offset:X} out of bounds for buffer of size 0x{len(buf):X}"
        )
    return struct.unpack_from("<I", buf, offset)[0]


def i32(buf: bytes, offset: int) -> int:
    if offset < 0 or offset + 4 > len(buf):
        raise CfgBinError(
            f"i32 read at 0x{offset:X} out of bounds for buffer of size 0x{len(buf):X}"
        )
    return struct.unpack_from("<i", buf, offset)[0]


def f32(buf: bytes, offset: int) -> float:
    if offset < 0 or offset + 4 > len(buf):
        raise CfgBinError(
            f"f32 read at 0x{offset:X} out of bounds for buffer of size 0x{len(buf):X}"
        )
    return struct.unpack_from("<f", buf, offset)[0]


def has_footer(buf: bytes) -> bool:
    """True if buffer ends with T2b footer magic `01 74 32 62` at `-0x10`."""
    if len(buf) < 0x20:
        return False
    return u32(buf, len(buf) - 0x10) == FOOTER_MAGIC


def footer_encoding(buf: bytes) -> str:
    """Return string encoding declared by T2b footer (`utf-8` or `cp932`).

    Verified on YKW3: byte `-0x0A` is `0x01` for UTF-8 (`*_text_en.cfg.bin`,
    `keyboard_setting.cfg.bin`) and `0x00` for CP932 (`yokaispot_common_dbg_0.01.cfg.bin`).
    """
    if not has_footer(buf):
        return "cp932"
    enc_flag = buf[len(buf) - 0x0A]
    return "utf-8" if enc_flag == 1 else "cp932"


def sniff_format(buf: bytes) -> str:
    """Sniff CfgBin subformat: `t2b-32`, `t2b-64`, `rdbn`, `compressed`, or `unknown`."""
    if len(buf) < 4:
        return "unknown"
    if buf[:4] == b"RDBN":
        return "rdbn"
    if has_footer(buf):
        # Check 32-bit T2b header plausibility
        if len(buf) >= HEADER_SIZE:
            nodes, str_off, str_sz, _ = struct.unpack_from("<4I", buf, 0)
            if 0x10 <= str_off <= len(buf) and str_off + str_sz <= len(buf):
                if nodes == 0 or (0x10 + nodes * 8 <= str_off):
                    return "t2b-32"
        return "t2b-64"
    # Check L5CC compressed signature (methods 1..4)
    w = struct.unpack_from("<I", buf, 0)[0]
    method, dec_sz = w & 7, w >> 3
    if method in (1, 2, 3, 4) and dec_sz >= len(buf) and dec_sz < 64 * 1024 * 1024:
        return "compressed"
    return "unknown"


def parse_header(buf: bytes) -> Header:
    if len(buf) < HEADER_SIZE:
        raise CfgBinError(
            f"truncated T2b header: 0x{len(buf):X} bytes (need >= 0x{HEADER_SIZE:X})"
        )
    nodes, str_off, str_sz, str_cnt = struct.unpack_from("<4I", buf, 0)
    if str_off < HEADER_SIZE or str_off > len(buf):
        raise CfgBinError(
            f"string_table_offset 0x{str_off:X} out of bounds (size 0x{len(buf):X})"
        )
    if str_off + str_sz > len(buf):
        raise CfgBinError(
            f"string table 0x{str_off:X}+0x{str_sz:X} exceeds buffer (0x{len(buf):X})"
        )
    return Header(
        nodes=nodes,
        string_table_offset=str_off,
        string_table_size=str_sz,
        string_count=str_cnt,
    )


def node_size(fields: int) -> int:
    """Byte size of a T2b node with `fields` fields."""
    if fields < 0:
        raise CfgBinError(f"negative field count: {fields}")
    type_bytes = (1 + (fields + 3) // 4 + 3) // 4 * 4
    return DESCRIPTOR_AT + type_bytes + 4 * fields


def node_field_types(buf: bytes, offset: int, fields: int) -> list[int]:
    """Decode 2-bit field types (`0=String`, `1=Int`, `2=Float`)."""
    types: list[int] = []
    for idx in range(fields):
        byte_val = buf[offset + 5 + (idx // 4)]
        shift = (idx % 4) * 2
        types.append((byte_val >> shift) & 0x3)
    return types


def node_values_offset(offset: int, fields: int) -> int:
    type_bytes = (1 + (fields + 3) // 4 + 3) // 4 * 4
    return offset + DESCRIPTOR_AT + type_bytes


def walk_nodes(buf: bytes, start: int = 0x10) -> Iterator[tuple[int, int, int]]:
    """Yield `(offset, tag_crc32, fields)` for every node declared at `+0x00`."""
    hdr = parse_header(buf)
    offset = start
    limit = hdr.string_table_offset
    for i in range(hdr.nodes):
        if offset + DESCRIPTOR_AT + 4 > limit:
            raise CfgBinError(
                f"node {i + 1}/{hdr.nodes} at 0x{offset:X} exceeds data zone (0x{limit:X})"
            )
        tag = u32(buf, offset)
        fields = buf[offset + 4]
        sz = node_size(fields)
        if offset + sz > limit:
            raise CfgBinError(
                f"node at 0x{offset:X} ({fields} fields, {sz} B) overflows 0x{limit:X}"
            )
        yield offset, tag, fields
        offset += sz


def walk_nodes_with_end(buf: bytes, start: int = 0x10) -> tuple[list[tuple[int, int, int]], int]:
    """Walk all nodes and return `(node_list, end_offset)`."""
    nodes = list(walk_nodes(buf, start=start))
    if not nodes:
        return nodes, start
    last_off, _, last_fields = nodes[-1]
    return nodes, last_off + node_size(last_fields)


def read_string_table(buf: bytes) -> dict[int, str]:
    """Decode main string table (`@0x04`, size `@0x08`) -> `{rel_off: str}`."""
    hdr = parse_header(buf)
    enc = footer_encoding(buf)
    start = hdr.string_table_offset
    end = min(len(buf), start + hdr.string_table_size)
    table = buf[start:end]
    out: dict[int, str] = {}
    pos = 0
    while pos < len(table):
        nul = table.find(b"\x00", pos)
        if nul == -1:
            break
        if nul >= pos:
            out[pos] = table[pos:nul].decode(enc, errors="replace")
        pos = nul + 1
    return out


def read_key_table(buf: bytes) -> dict[int, str]:
    """Read Key Table after string table and verify each tag CRC32 IEEE."""
    hdr = parse_header(buf)
    key_off = (hdr.string_table_offset + hdr.string_table_size + 0xF) & ~0xF
    if key_off + 0x10 > len(buf):
        return {}
    key_len, key_count, str_off, str_len = struct.unpack_from("<4I", buf, key_off)
    if key_off + key_len > len(buf):
        return {}
    str_base = key_off + str_off
    out: dict[int, str] = {}
    for i in range(key_count):
        rec_off = key_off + 0x10 + i * 8
        if rec_off + 8 > str_base:
            break
        crc, rel = struct.unpack_from("<II", buf, rec_off)
        spos = str_base + rel
        if spos >= len(buf) or spos >= str_base + str_len:
            continue
        nul = buf.find(b"\x00", spos, min(len(buf), str_base + str_len))
        if nul == -1:
            continue
        raw_name = buf[spos:nul]
        if (zlib.crc32(raw_name) & 0xFFFFFFFF) == crc:
            out[crc] = raw_name.decode("ascii", errors="replace")
    return out


def node_values(
    buf: bytes, offset: int, fields: int, strings: dict[int, str] | None = None
) -> list[int | float | str]:
    types = node_field_types(buf, offset, fields)
    voff = node_values_offset(offset, fields)
    out: list[int | float | str] = []
    for idx, ftype in enumerate(types):
        pos = voff + 4 * idx
        if ftype == 0:
            so = i32(buf, pos)
            if so == -1:
                out.append("")
            elif strings is not None:
                out.append(strings.get(so, f"str@{so}"))
            else:
                out.append(so)
        elif ftype == 2:
            out.append(f32(buf, pos))
        else:
            out.append(i32(buf, pos))
    return out


def analyze_cfgbin(buf: bytes) -> dict[str, object]:
    """Sniff, parse, and verify node/tag stride invariants for a `.cfg.bin` buffer."""
    fmt = sniff_format(buf)
    if fmt != "t2b-32":
        return {
            "format": fmt,
            "size": len(buf),
            "nodes": 0,
            "string_table_offset": "0x0",
            "string_table_size": 0,
            "encoding": "unknown",
            "has_t2b_footer": has_footer(buf),
            "node_walk_gap_bytes": 0,
            "tags": {},
        }

    hdr = parse_header(buf)
    keys = read_key_table(buf)
    nodes, walk_end = walk_nodes_with_end(buf)
    gap = hdr.string_table_offset - walk_end
    if gap < 0:
        raise CfgBinError(
            f"node walk end 0x{walk_end:X} > string_table_offset 0x{hdr.string_table_offset:X}"
        )

    grouped: dict[str, dict[str, object]] = {}
    for off, crc, fields in nodes:
        tname = keys.get(crc, f"0x{crc:08X}")
        sz = node_size(fields)
        rec = grouped.get(tname)
        if rec is None:
            rec = {
                "count": 0,
                "fields_set": set(),
                "sizes": [],
                "offsets": [],
            }
            grouped[tname] = rec
        rec["count"] = int(rec["count"]) + 1  # type: ignore[arg-type]
        rec["fields_set"].add(fields)  # type: ignore[attr-defined]
        rec["sizes"].append(sz)  # type: ignore[attr-defined]
        rec["offsets"].append(off)  # type: ignore[attr-defined]

    tags_out: dict[str, dict[str, object]] = {}
    for tname, rec in sorted(grouped.items(), key=lambda kv: (-int(kv[1]["count"]), kv[0])):  # type: ignore[arg-type]
        cnt = int(rec["count"])  # type: ignore[arg-type]
        fset = sorted(rec["fields_set"])  # type: ignore[arg-type]
        sizes: list[int] = rec["sizes"]  # type: ignore[assignment]
        offs: list[int] = rec["offsets"]  # type: ignore[assignment]
        section_size = sum(sizes)
        if len(fset) == 1:
            fields_val = fset[0]
            stride = sizes[0]
            contiguous = all(offs[i + 1] - offs[i] == stride for i in range(len(offs) - 1))
            exact_product = cnt * stride == section_size
        else:
            fields_val = -1
            stride = -1
            contiguous = False
            exact_product = False
        tags_out[tname] = {
            "count": cnt,
            "fields": fields_val,
            "stride": stride,
            "section_size": section_size,
            "contiguous": contiguous,
            "exact_product": exact_product,
        }

    return {
        "format": fmt,
        "size": len(buf),
        "nodes": hdr.nodes,
        "string_table_offset": f"0x{hdr.string_table_offset:x}",
        "string_table_size": hdr.string_table_size,
        "encoding": footer_encoding(buf),
        "has_t2b_footer": has_footer(buf),
        "node_walk_gap_bytes": gap,
        "tags": tags_out,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Sniff and inspect Level-5 CfgBin files")
    parser.add_argument("path", help="Path to .cfg.bin file")
    parser.add_argument("--tags", action="store_true", help="List tags and stride checks")
    parser.add_argument("--dump", type=int, default=0, metavar="N", help="Dump first N nodes")
    args = parser.parse_args(argv)

    try:
        with open(args.path, "rb") as fh:
            buf = fh.read()
        info = analyze_cfgbin(buf)
    except (OSError, CfgBinError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    print(
        f"{args.path}: fmt={info['format']}, size={info['size']} B, "
        f"nodes={info['nodes']}, str_off={info['string_table_offset']}, "
        f"gap={info['node_walk_gap_bytes']} B, enc={info['encoding']}, "
        f"t2b={info['has_t2b_footer']}"
    )
    if info["format"] == "t2b-32" and (args.tags or args.dump == 0):
        tags: dict[str, dict[str, object]] = info["tags"]  # type: ignore[assignment]
        for tname, tinfo in list(tags.items())[:25]:
            print(
                f"  {tname}: count={tinfo['count']} fields={tinfo['fields']} "
                f"stride={tinfo['stride']} sec={tinfo['section_size']} "
                f"exact={tinfo['exact_product']} contig={tinfo['contiguous']}"
            )
    if info["format"] == "t2b-32" and args.dump > 0:
        keys = read_key_table(buf)
        strings = read_string_table(buf)
        for idx, (off, crc, nf) in enumerate(walk_nodes(buf)):
            if idx >= args.dump:
                break
            tag = keys.get(crc, f"0x{crc:08X}")
            print(f"  [{idx:4d}] @0x{off:04X} {tag} {node_values(buf, off, nf, strings)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
