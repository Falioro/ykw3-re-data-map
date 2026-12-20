"""Parseurs Level-5 XQ32 (scripts `.xq`) et XPCK (archives `.pck`/`.xc`) pour Yo-kai Watch 3.

Vérifié sur `yw_a.fa` (`CTR-P-ALZP`) :
- `XQ32` : en-tête `0x20` octets (`<4s10H` + 8 octets de bourrage) pointant vers 5 tables
  compressées L5CC (méthodes 0..3) :
  - `func`  : `func_count * 24` octets
  - `jump`  : `jump_count * 12` octets
  - `instr` : `instr_count * 12` octets
  - `arg`   : `arg_count * 8` octets
  - `str`   : chaînes CP932 terminées par NUL
- `XPCK` : en-tête `0x14` octets (`<4sHHHHHHI`), `file_count = fc & 0xFFF`,
  `data_shift = (fc >> 12) & 0xF`, `info_size = file_count * 12`, table de noms L5CC.

Python 3.10+ stdlib uniquement.
"""

from __future__ import annotations

import argparse
import struct
from dataclasses import dataclass
from pathlib import Path
from typing import Any

try:
    from . import l5cc
except ImportError:
    import l5cc  # type: ignore[no-redef]

XQ32_MAGIC = b"XQ32"
XQ32_HEADER_SIZE = 0x20
XQ32_FUNC_STRIDE = 24
XQ32_JUMP_STRIDE = 12
XQ32_INSTR_STRIDE = 12
XQ32_ARG_STRIDE = 8

XPCK_MAGIC = b"XPCK"
XPCK_HEADER_SIZE = 0x14
XPCK_INFO_STRIDE = 12


class XqFormatError(ValueError):
    """Tampon XQ32 ou XPCK invalide."""


@dataclass(frozen=True)
class Xq32Header:
    func_count: int
    func_off: int
    jump_off: int
    jump_count: int
    instr_off: int
    instr_count: int
    arg_off: int
    arg_count: int
    global_count: int
    str_off: int


@dataclass(frozen=True)
class XpckEntry:
    crc32: int
    name: str
    offset: int
    size: int


def _decompress_section(buf: bytes, off: int, label: str) -> tuple[int, bytes]:
    if off < 0 or off + 4 > len(buf):
        raise XqFormatError(f"XQ32 {label} offset 0x{off:X} out of bounds (size 0x{len(buf):X})")
    method, _ = l5cc.inspect_l5_header(buf[off:])
    return method, l5cc.decompress_l5(buf[off:])


def parse_xq32_header(buf: bytes) -> Xq32Header:
    if len(buf) < XQ32_HEADER_SIZE:
        raise XqFormatError(f"XQ32 header truncated: {len(buf)} < {XQ32_HEADER_SIZE}")
    if buf[:4] != XQ32_MAGIC:
        raise XqFormatError(f"Bad XQ32 magic: {buf[:4]!r}")
    fc, fo, jo, jc, io, ic, ao, ac, gc, so = struct.unpack_from("<10H", buf, 4)
    return Xq32Header(
        func_count=fc,
        func_off=fo * 4,
        jump_off=jo * 4,
        jump_count=jc,
        instr_off=io * 4,
        instr_count=ic,
        arg_off=ao * 4,
        arg_count=ac,
        global_count=gc,
        str_off=so * 4,
    )


def parse_xq32(buf: bytes) -> dict[str, Any]:
    """Décompresse les 5 sections d'un script `XQ32` et vérifie chaque `count * stride`."""
    hdr = parse_xq32_header(buf)
    m_func, b_func = _decompress_section(buf, hdr.func_off, "func")
    m_jump, b_jump = _decompress_section(buf, hdr.jump_off, "jump")
    m_instr, b_instr = _decompress_section(buf, hdr.instr_off, "instr")
    m_arg, b_arg = _decompress_section(buf, hdr.arg_off, "arg")
    m_str, b_str = _decompress_section(buf, hdr.str_off, "str")

    checks = {
        "func": (len(b_func), hdr.func_count * XQ32_FUNC_STRIDE),
        "jump": (len(b_jump), hdr.jump_count * XQ32_JUMP_STRIDE),
        "instr": (len(b_instr), hdr.instr_count * XQ32_INSTR_STRIDE),
        "arg": (len(b_arg), hdr.arg_count * XQ32_ARG_STRIDE),
    }
    for label, (actual, expected) in checks.items():
        if actual != expected:
            raise XqFormatError(f"XQ32 {label} size mismatch: {actual} != {expected}")

    strings: list[str] = []
    pos = 0
    while pos < len(b_str):
        nul = b_str.find(b"\x00", pos)
        if nul == -1:
            break
        if nul > pos:
            strings.append(b_str[pos:nul].decode("cp932", errors="replace"))
        pos = nul + 1

    return {
        "header": hdr,
        "methods": {
            "func": m_func,
            "jump": m_jump,
            "instr": m_instr,
            "arg": m_arg,
            "str": m_str,
        },
        "sizes": {
            "func": len(b_func),
            "jump": len(b_jump),
            "instr": len(b_instr),
            "arg": len(b_arg),
            "str": len(b_str),
        },
        "raw": {
            "func": b_func,
            "jump": b_jump,
            "instr": b_instr,
            "arg": b_arg,
            "str": b_str,
        },
        "strings": strings,
    }


def parse_xpck(buf: bytes) -> dict[str, Any]:
    """Parse une archive `XPCK` (`.pck`, `.xc`, etc.) et vérifie sa table de fichiers."""
    if len(buf) < XPCK_HEADER_SIZE:
        raise XqFormatError(f"XPCK header truncated: {len(buf)} < {XPCK_HEADER_SIZE}")
    if buf[:4] != XPCK_MAGIC:
        raise XqFormatError(f"Bad XPCK magic: {buf[:4]!r}")
    _, fc_raw, info_off_w, name_off_w, data_off_w, info_sz_w, name_sz_w, data_sz_w = (
        struct.unpack_from("<4sHHHHHHI", buf, 0)
    )
    file_count = fc_raw & 0xFFF
    shift = (fc_raw >> 12) & 0xF
    info_off = info_off_w * 4
    name_off = name_off_w * 4
    data_off = data_off_w * 4
    info_sz = info_sz_w * 4
    name_sz = name_sz_w * 4
    data_sz = data_sz_w * 4

    if info_sz != file_count * XPCK_INFO_STRIDE:
        raise XqFormatError(
            f"XPCK info_size mismatch: {info_sz} != {file_count}*{XPCK_INFO_STRIDE}"
        )
    if name_off + name_sz > len(buf) or data_off + data_sz > len(buf):
        raise XqFormatError("XPCK section extends past buffer end")

    names_blob = l5cc.decompress_l5(buf[name_off : name_off + name_sz])
    entries: list[XpckEntry] = []
    for i in range(file_count):
        rec_off = info_off + i * XPCK_INFO_STRIDE
        crc, rel_name, f_off_lo, f_sz_lo, f_off_hi, f_sz_hi = struct.unpack_from(
            "<IHHHBB", buf, rec_off
        )
        end = names_blob.find(b"\x00", rel_name)
        if end == -1:
            end = len(names_blob)
        fname = names_blob[rel_name:end].decode("ascii", errors="replace")
        abs_off = data_off + ((f_off_lo | (f_off_hi << 16)) << 2)
        f_sz = f_sz_lo | (f_sz_hi << 16)
        entries.append(XpckEntry(crc32=crc, name=fname, offset=abs_off, size=f_sz))

    return {
        "file_count": file_count,
        "shift": shift,
        "info_off": info_off,
        "info_size": info_sz,
        "name_off": name_off,
        "name_size": name_sz,
        "data_off": data_off,
        "data_size": data_sz,
        "entries": entries,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Inspect Level-5 XQ32 scripts and XPCK archives")
    parser.add_argument("path", type=Path, help="Path to .xq, .pck, or .xc file")
    args = parser.parse_args(argv)
    buf = args.path.read_bytes()
    if buf[:4] == XQ32_MAGIC:
        info = parse_xq32(buf)
        hdr: Xq32Header = info["header"]
        print(
            f"XQ32 {args.path.name}: func={hdr.func_count}, jump={hdr.jump_count}, "
            f"instr={hdr.instr_count}, arg={hdr.arg_count}, global={hdr.global_count}, "
            f"strings={len(info['strings'])}"
        )
        for k, sz in info["sizes"].items():
            print(f"  {k:5s}: {sz} B (L5CC m={info['methods'][k]})")
    elif buf[:4] == XPCK_MAGIC:
        info = parse_xpck(buf)
        print(
            f"XPCK {args.path.name}: files={info['file_count']}, shift={info['shift']}, "
            f"info={info['info_size']} B, data_off=0x{info['data_off']:X}, data={info['data_size']} B"
        )
        for e in info["entries"]:
            print(f"  0x{e.crc32:08X} {e.name} @0x{e.offset:X} ({e.size} B)")
    else:
        raise XqFormatError(f"Unknown magic: {buf[:4]!r}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
