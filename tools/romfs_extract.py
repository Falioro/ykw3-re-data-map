"""IVFC Level-3 RomFS parser and selective file extractor for unencrypted 3DS `.3ds` ROMs.

Parses NCCH Partition 0 RomFS IVFC header, Level 3 directory/file entry tables,
optionally cross-checks paths against `ctrtool --listromfs` output, and extracts
selected files (e.g. `*.fa` archives) using chunked streaming.

Python 3.10+ stdlib only.
"""

from __future__ import annotations

import argparse
import fnmatch
import struct
import sys
from dataclasses import dataclass
from pathlib import Path

CHUNK_SIZE = 4 * 1024 * 1024
SENTINEL = 0xFFFFFFFF


class RomFSError(ValueError):
    """Invalid IVFC / RomFS structure or cross-check mismatch."""


@dataclass(frozen=True)
class IvfcLayout:
    romfs_offset_abs: int
    romfs_size: int
    ivfc_magic: str
    ivfc_version: int
    master_hash_size: int
    block_size: int
    level3_offset_rel: int
    level3_offset_abs: int
    dir_entry_offset_rel_l3: int
    dir_entry_size: int
    file_entry_offset_rel_l3: int
    file_entry_size: int
    file_data_offset_rel_l3: int
    file_data_offset_abs: int


@dataclass(frozen=True)
class RomFsFile:
    romfs_path: str
    size: int
    l3_data_rel: int
    abs_offset_3ds: int


def _align_up(val: int, align: int) -> int:
    return (val + align - 1) & ~(align - 1)


def parse_ivfc_layout(rom_path: str | Path, part0_offset: int | None = None) -> IvfcLayout:
    """Parse NCCH0 RomFS IVFC and Level-3 headers."""
    with open(rom_path, "rb") as f:
        if part0_offset is None:
            f.seek(0x100)
            if f.read(4) != b"NCSD":
                raise RomFSError("Missing NCSD magic at 0x100")
            f.seek(0x120)
            p0_u, p0_sz_u = struct.unpack("<II", f.read(8))
            if p0_sz_u == 0:
                raise RomFSError("Partition 0 is empty")
            part0_offset = p0_u * 0x200

        f.seek(part0_offset + 0x100)
        if f.read(4) != b"NCCH":
            raise RomFSError(f"Missing NCCH magic at 0x{part0_offset + 0x100:X}")
        f.seek(part0_offset + 0x18F)
        crypto_flag = f.read(1)[0]
        if not (crypto_flag & 0x04):
            raise RomFSError(f"Partition 0 is encrypted (NCCH+0x18F=0x{crypto_flag:02X})")

        f.seek(part0_offset + 0x1B0)
        romfs_off_u, romfs_sz_u = struct.unpack("<II", f.read(8))
        romfs_abs = part0_offset + romfs_off_u * 0x200
        romfs_sz = romfs_sz_u * 0x200

        f.seek(romfs_abs)
        ivfc = f.read(0x60)
        if len(ivfc) != 0x60 or ivfc[:4] != b"IVFC":
            raise RomFSError(f"Missing IVFC magic at 0x{romfs_abs:X}")
        ivfc_ver, master_hash_sz = struct.unpack_from("<II", ivfc, 4)
        # Level 3 descriptor is at +0x3C (lvl index 2): (logical_off u64, size u64, blk_log2 u32)
        _, _, blk_log2 = struct.unpack_from("<QQI", ivfc, 0x0C + 2 * 0x18)
        block_size = 1 << blk_log2
        level3_rel = _align_up(0x60 + master_hash_sz, block_size)
        level3_abs = romfs_abs + level3_rel

        f.seek(level3_abs)
        l3_hdr = f.read(0x28)
        if len(l3_hdr) != 0x28:
            raise RomFSError(f"Truncated Level-3 RomFS header at 0x{level3_abs:X}")
        (
            hdr_sz,
            _dhash_off,
            _dhash_sz,
            dent_off,
            dent_sz,
            _fhash_off,
            _fhash_sz,
            fent_off,
            fent_sz,
            data_off,
        ) = struct.unpack("<10I", l3_hdr)
        if hdr_sz != 0x28:
            raise RomFSError(f"Unexpected RomFS Level-3 header size: 0x{hdr_sz:X}")

    return IvfcLayout(
        romfs_offset_abs=romfs_abs,
        romfs_size=romfs_sz,
        ivfc_magic="IVFC",
        ivfc_version=ivfc_ver,
        master_hash_size=master_hash_sz,
        block_size=block_size,
        level3_offset_rel=level3_rel,
        level3_offset_abs=level3_abs,
        dir_entry_offset_rel_l3=dent_off,
        dir_entry_size=dent_sz,
        file_entry_offset_rel_l3=fent_off,
        file_entry_size=fent_sz,
        file_data_offset_rel_l3=data_off,
        file_data_offset_abs=level3_abs + data_off,
    )


def list_romfs_files(
    rom_path: str | Path, layout: IvfcLayout | None = None
) -> tuple[IvfcLayout, list[RomFsFile]]:
    """Enumerate all files in RomFS Level 3."""
    if layout is None:
        layout = parse_ivfc_layout(rom_path)

    with open(rom_path, "rb") as f:
        f.seek(layout.level3_offset_abs + layout.dir_entry_offset_rel_l3)
        dents = f.read(layout.dir_entry_size)
        f.seek(layout.level3_offset_abs + layout.file_entry_offset_rel_l3)
        fents = f.read(layout.file_entry_size)

    if len(dents) != layout.dir_entry_size or len(fents) != layout.file_entry_size:
        raise RomFSError("Truncated RomFS Level-3 directory or file entry table")

    out: list[RomFsFile] = []

    def read_dir(off: int) -> tuple[int, int, int, int, str]:
        _parent, sibling, child_dir, first_file, _hash_next, name_len = struct.unpack_from(
            "<6I", dents, off
        )
        name = dents[off + 0x18 : off + 0x18 + name_len].decode("utf-16-le")
        return sibling, child_dir, first_file, name_len, name

    def walk(dir_off: int, prefix: str) -> None:
        _, child_dir, first_file, _, dname = read_dir(dir_off)
        cur_path = prefix + (dname + "/" if dname else "")

        foff = first_file
        while foff != SENTINEL:
            _parent_dir, next_file, data_rel, data_sz, _hash_next, fn_len = struct.unpack_from(
                "<IIQQII", fents, foff
            )
            fname = fents[foff + 0x20 : foff + 0x20 + fn_len].decode("utf-16-le")
            out.append(
                RomFsFile(
                    romfs_path=cur_path + fname,
                    size=data_sz,
                    l3_data_rel=data_rel,
                    abs_offset_3ds=layout.file_data_offset_abs + data_rel,
                )
            )
            foff = next_file

        coff = child_dir
        while coff != SENTINEL:
            sibling, _, _, _, _ = read_dir(coff)
            walk(coff, cur_path)
            coff = sibling

    walk(0, "/")
    return layout, out


def parse_ctrtool_romfs_list(list_path: str | Path) -> set[str]:
    """Parse `ctrtool --listromfs` output into normalized `/path/to/file` strings."""
    lines = Path(list_path).read_text(encoding="utf-8-sig", errors="replace").splitlines()
    in_fs = False
    stack: list[tuple[int, str]] = []
    files: set[str] = set()
    for line in lines:
        if not in_fs:
            if line.strip() == "[RomFs Filesystem]":
                in_fs = True
            continue
        if not line.strip():
            continue
        indent = len(line) - len(line.lstrip(" "))
        token = line.strip()
        if token == "RomFs:/":
            stack = [(indent, "")]
            continue
        while stack and stack[-1][0] >= indent:
            stack.pop()
        parent = "/".join(p for _, p in stack if p)
        if token.endswith("/"):
            stack.append((indent, token[:-1]))
        else:
            full = f"/{parent}/{token}" if parent else f"/{token}"
            files.add(full)
    return files


def extract_selected(
    rom_path: str | Path,
    out_dir: str | Path,
    *,
    patterns: list[str] | None = None,
    preserve_path: bool = False,
    overwrite: bool = False,
) -> list[tuple[RomFsFile, Path]]:
    """Selectively extract matching RomFS files to `out_dir`."""
    _, files = list_romfs_files(rom_path)
    if patterns:
        selected = [
            rf
            for rf in files
            if any(
                fnmatch.fnmatch(rf.romfs_path.lstrip("/"), pat.lstrip("/"))
                or fnmatch.fnmatch(Path(rf.romfs_path).name, pat)
                for pat in patterns
            )
        ]
    else:
        selected = [rf for rf in files if "/" not in rf.romfs_path.lstrip("/") and rf.romfs_path.endswith(".fa")]

    out_root = Path(out_dir)
    out_root.mkdir(parents=True, exist_ok=True)
    extracted: list[tuple[RomFsFile, Path]] = []

    with open(rom_path, "rb") as src:
        for rf in selected:
            rel = rf.romfs_path.lstrip("/") if preserve_path else Path(rf.romfs_path).name
            dest = out_root / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            if not overwrite and dest.exists() and dest.stat().st_size == rf.size:
                extracted.append((rf, dest))
                continue
            src.seek(rf.abs_offset_3ds)
            remaining = rf.size
            with open(dest, "wb") as dst:
                while remaining > 0:
                    chunk = src.read(min(CHUNK_SIZE, remaining))
                    if not chunk:
                        raise RomFSError(f"Unexpected EOF extracting {rf.romfs_path}")
                    dst.write(chunk)
                    remaining -= len(chunk)
            extracted.append((rf, dest))
    return extracted


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Selective IVFC Level-3 RomFS extractor")
    parser.add_argument("rom", type=Path, help="Path to unencrypted .3ds ROM")
    parser.add_argument("--out", type=Path, default=Path("work"), help="Output directory")
    parser.add_argument(
        "--pattern",
        action="append",
        dest="patterns",
        help="Filename or glob pattern to extract (repeatable; default: root *.fa)",
    )
    parser.add_argument("--list", action="store_true", help="List RomFS files and exit")
    parser.add_argument("--verify-list", type=Path, help="Cross-check against ctrtool romfs_list.txt")
    parser.add_argument("--preserve-path", action="store_true", help="Preserve RomFS subdirs")
    parser.add_argument("--overwrite", action="store_true", help="Overwrite existing files")
    args = parser.parse_args(argv)

    try:
        layout, files = list_romfs_files(args.rom)
        if args.verify_list:
            expected = parse_ctrtool_romfs_list(args.verify_list)
            actual = {rf.romfs_path for rf in files}
            if expected != actual:
                missing = sorted(expected - actual)[:5]
                extra = sorted(actual - expected)[:5]
                raise RomFSError(
                    f"RomFS list mismatch vs {args.verify_list}: missing={missing}, extra={extra}"
                )
            print(f"Cross-check ok: {len(actual)} files match {args.verify_list}")

        if args.list:
            for rf in files:
                print(f"{rf.size:>12}  0x{rf.abs_offset_3ds:09X}  {rf.romfs_path}")
            return 0

        extracted = extract_selected(
            args.rom,
            args.out,
            patterns=args.patterns,
            preserve_path=args.preserve_path,
            overwrite=args.overwrite,
        )
    except (OSError, RomFSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    for rf, dest in extracted:
        print(f"Extracted {rf.romfs_path} ({rf.size:,} B @ 0x{rf.abs_offset_3ds:X}) -> {dest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
