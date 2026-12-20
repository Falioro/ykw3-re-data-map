"""ARC0 archive parser, verifier, and extractor for Yo-kai Watch 3 (`yw_a.fa`, `yw_lg_en.fa`).

Header layout (0x48 bytes):
- +0x00: magic `ARC0`
- +0x04..+0x20: `<7I` -> `dirs_off`, `dir_hashes_off`, `entries_off`, `names_off`,
  `data_off`, `dir_word` (`dir_count = dir_word & 0xFFFF`), `file_count`.

Follows 4 L5CC-compressed tables:
- `dirs` (`dirs_off .. dir_hashes_off`, 20 B/record)
- `dir_hashes` (`dir_hashes_off .. entries_off`, 4 B/hash)
- `entries` (`entries_off .. names_off`, 16 B/record)
- `names` (`names_off .. data_off`, CP932 NUL-terminated strings)

Python 3.10+ stdlib only.
"""

from __future__ import annotations

import argparse
import struct
import sys
import zlib
from dataclasses import dataclass
from pathlib import Path

_THIS_DIR = Path(__file__).resolve().parent
if str(_THIS_DIR) not in sys.path:
    sys.path.insert(0, str(_THIS_DIR))

from l5cc import L5CCError, decompress_l5, inspect_l5_header  # noqa: E402

ARC0_MAGIC = b"ARC0"
ARC0_HEADER_SIZE = 0x48
ARC0_DIR_SIZE = 20
ARC0_ENTRY_SIZE = 16


class ArchiveError(ValueError):
    """Invalid ARC0 header, table, CRC32, or requested entry."""


@dataclass(frozen=True)
class Entry:
    name: str
    size: int
    offset: int
    data_base: int

    @property
    def absolute(self) -> int:
        return self.offset + self.data_base


@dataclass(frozen=True)
class Arc0Header:
    dirs_off: int
    dir_hashes_off: int
    entries_off: int
    names_off: int
    data_off: int
    dir_word: int
    dir_count: int
    file_count: int


@dataclass(frozen=True)
class Arc0Inspection:
    header: Arc0Header
    entries: dict[str, Entry]
    all_entries: list[Entry]
    l5cc_tables: dict[str, dict[str, object]]
    sentinel_dirs_count: int
    duplicate_names_count: int
    duplicate_names: list[str]
    crc32_verified_dirs: int
    crc32_verified_files: int


def _read_cstr(names: bytes, off: int) -> bytes:
    if off < 0 or off >= len(names):
        raise ArchiveError(f"name offset out of bounds: 0x{off:X} >= 0x{len(names):X}")
    end = names.find(b"\x00", off)
    if end == -1:
        raise ArchiveError(f"unterminated string at 0x{off:X}")
    return names[off:end]


def _read_l5_table(handle, start: int, end: int, label: str) -> tuple[int, int, bytes]:
    if end <= start:
        raise ArchiveError(f"empty ARC0 table {label}: 0x{start:X}..0x{end:X}")
    handle.seek(start)
    blob = handle.read(end - start)
    if len(blob) != end - start:
        raise ArchiveError(f"truncated ARC0 table {label} ({len(blob)} / {end - start} B)")
    try:
        method, _ = inspect_l5_header(blob)
        dec = decompress_l5(blob)
    except L5CCError as exc:
        raise ArchiveError(f"L5CC decompression failed for {label}: {exc}") from exc
    return method, len(blob), dec


def read_arc0_header(archive: str | Path) -> Arc0Header:
    path = Path(archive)
    with path.open("rb") as handle:
        handle.seek(0, 2)
        total = handle.tell()
        if total < ARC0_HEADER_SIZE:
            raise ArchiveError(f"truncated ARC0 header: {total} B")
        handle.seek(0)
        hdr = handle.read(ARC0_HEADER_SIZE)
    if hdr[:4] != ARC0_MAGIC:
        raise ArchiveError(f"missing ARC0 magic: {hdr[:4]!r}")

    dirs_off, dir_hashes_off, entries_off, names_off, data_off, dir_word, file_count = (
        struct.unpack_from("<7I", hdr, 4)
    )
    if not (
        ARC0_HEADER_SIZE <= dirs_off < dir_hashes_off < entries_off < names_off < data_off <= total
    ):
        raise ArchiveError("inconsistent ARC0 header offsets")

    return Arc0Header(
        dirs_off=dirs_off,
        dir_hashes_off=dir_hashes_off,
        entries_off=entries_off,
        names_off=names_off,
        data_off=data_off,
        dir_word=dir_word,
        dir_count=dir_word & 0xFFFF,
        file_count=file_count,
    )


def inspect_arc0(archive: str | Path, *, verify_crc: bool = True) -> Arc0Inspection:
    """Parse and verify all ARC0 tables (`dirs`, `dir_hashes`, `entries`, `names`)."""
    hdr = read_arc0_header(archive)
    with Path(archive).open("rb") as handle:
        dirs_m, dirs_csz, dirs_buf = _read_l5_table(handle, hdr.dirs_off, hdr.dir_hashes_off, "dirs")
        dh_m, dh_csz, dh_buf = _read_l5_table(handle, hdr.dir_hashes_off, hdr.entries_off, "dir_hashes")
        ent_m, ent_csz, entries_buf = _read_l5_table(handle, hdr.entries_off, hdr.names_off, "entries")
        nam_m, nam_csz, names_buf = _read_l5_table(handle, hdr.names_off, hdr.data_off, "names")

    if len(dirs_buf) < hdr.dir_count * ARC0_DIR_SIZE:
        raise ArchiveError(
            f"dirs table too short: {len(dirs_buf)} < {hdr.dir_count * ARC0_DIR_SIZE}"
        )
    if len(entries_buf) < hdr.file_count * ARC0_ENTRY_SIZE:
        raise ArchiveError(
            f"entries table too short: {len(entries_buf)} < {hdr.file_count * ARC0_ENTRY_SIZE}"
        )

    dirs_padding = len(dirs_buf) - hdr.dir_count * ARC0_DIR_SIZE
    entries_padding = len(entries_buf) - hdr.file_count * ARC0_ENTRY_SIZE

    l5cc_tables: dict[str, dict[str, object]] = {
        "dirs": {
            "method": dirs_m,
            "compressed_bytes": dirs_csz,
            "decompressed_bytes": len(dirs_buf),
            "record_stride": ARC0_DIR_SIZE,
            "record_count": hdr.dir_count,
            "exact_multiple": dirs_padding == 0,
            "padding_bytes": dirs_padding,
        },
        "dir_hashes": {
            "method": dh_m,
            "compressed_bytes": dh_csz,
            "decompressed_bytes": len(dh_buf),
        },
        "entries": {
            "method": ent_m,
            "compressed_bytes": ent_csz,
            "decompressed_bytes": len(entries_buf),
            "record_stride": ARC0_ENTRY_SIZE,
            "record_count": hdr.file_count,
            "exact_multiple": entries_padding == 0,
            "padding_bytes": entries_padding,
        },
        "names": {
            "method": nam_m,
            "compressed_bytes": nam_csz,
            "decompressed_bytes": len(names_buf),
        },
    }

    out: dict[str, Entry] = {}
    all_entries: list[Entry] = []
    duplicate_names: list[str] = []
    sentinel_dirs_count = 0
    crc32_verified_dirs = 0
    crc32_verified_files = 0

    for d in range(hdr.dir_count):
        dir_crc, _, _, first_file, fcnt, fnames_off, dname_off = struct.unpack_from(
            "<IHHHHII", dirs_buf, d * ARC0_DIR_SIZE
        )
        dname_raw = _read_cstr(names_buf, dname_off)
        if dir_crc == 0xFFFFFFFF:
            sentinel_dirs_count += 1
            if dname_raw:
                continue
        else:
            if verify_crc:
                calc_dir_crc = zlib.crc32(dname_raw) & 0xFFFFFFFF
                if calc_dir_crc != dir_crc:
                    raise ArchiveError(
                        f"invalid dir CRC32 for {dname_raw!r}: 0x{calc_dir_crc:08X} != 0x{dir_crc:08X}"
                    )
                crc32_verified_dirs += 1

        dname = dname_raw.decode("cp932", errors="replace")
        if first_file + fcnt > hdr.file_count:
            raise ArchiveError(
                f"dir {dname!r}: file range {first_file}+{fcnt} > {hdr.file_count}"
            )
        for idx in range(first_file, first_file + fcnt):
            fcrc, name_off, rel_off, size = struct.unpack_from(
                "<4I", entries_buf, idx * ARC0_ENTRY_SIZE
            )
            fname_raw = _read_cstr(names_buf, fnames_off + name_off)
            if verify_crc:
                calc_fcrc = zlib.crc32(fname_raw) & 0xFFFFFFFF
                if calc_fcrc != fcrc:
                    raise ArchiveError(
                        f"invalid file CRC32 in {dname!r} for {fname_raw!r}: "
                        f"0x{calc_fcrc:08X} != 0x{fcrc:08X}"
                    )
                crc32_verified_files += 1

            full_name = dname + fname_raw.decode("cp932", errors="replace")
            entry = Entry(name=full_name, size=size, offset=rel_off, data_base=hdr.data_off)
            all_entries.append(entry)
            if full_name in out:
                duplicate_names.append(full_name)
            else:
                out[full_name] = entry

    if len(all_entries) != hdr.file_count:
        raise ArchiveError(
            f"rebuilt {len(all_entries)} entries, expected {hdr.file_count}"
        )

    return Arc0Inspection(
        header=hdr,
        entries=out,
        all_entries=all_entries,
        l5cc_tables=l5cc_tables,
        sentinel_dirs_count=sentinel_dirs_count,
        duplicate_names_count=len(duplicate_names),
        duplicate_names=duplicate_names,
        crc32_verified_dirs=crc32_verified_dirs,
        crc32_verified_files=crc32_verified_files,
    )


def read_arc0_index(archive: str | Path, *, verify_crc: bool = True) -> dict[str, Entry]:
    """Return `{full_name: Entry}` for an ARC0 archive after CRC32 verification."""
    return inspect_arc0(archive, verify_crc=verify_crc).entries


def read_entry(archive: str | Path, entry: Entry) -> bytes:
    with Path(archive).open("rb") as handle:
        handle.seek(0, 2)
        total = handle.tell()
        if entry.absolute + entry.size > total:
            raise ArchiveError(
                f"{entry.name}: 0x{entry.absolute:X} + {entry.size} exceeds archive (0x{total:X})"
            )
        handle.seek(entry.absolute)
        return handle.read(entry.size)


def extract(
    archive: str | Path,
    name: str,
    out_dir: str | Path,
    *,
    preserve_path: bool = False,
) -> tuple[Path, bytes]:
    entries = read_arc0_index(archive)
    if name not in entries:
        raise ArchiveError(f"{name!r} not found in archive")
    entry = entries[name]
    blob = read_entry(archive, entry)
    out = Path(out_dir) / (Path(name) if preserve_path else Path(name).name)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(blob)
    return out, blob


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Inspect and extract Level-5 ARC0 archives")
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--name", help="Full internal archive path to extract")
    parser.add_argument("--out", type=Path, default=Path("extracted"))
    parser.add_argument("--preserve-path", action="store_true", help="Preserve subdirectories")
    parser.add_argument("--list", action="store_true", help="List archive entries")
    parser.add_argument("--grep", help="Filter listed entries by substring")
    parser.add_argument("--write-index", type=Path, help="Optional output index text file")
    args = parser.parse_args(argv)

    try:
        info = inspect_arc0(args.archive)
    except (OSError, ArchiveError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    if args.write_index:
        lines = [
            f"{e.size}\t0x{e.offset:08X}\t0x{e.absolute:08X}\t{e.name}"
            for e in sorted(info.all_entries, key=lambda x: x.name)
        ]
        args.write_index.parent.mkdir(parents=True, exist_ok=True)
        args.write_index.write_text("\n".join(lines) + "\n", encoding="utf-8")

    if args.list:
        for entry in sorted(info.all_entries, key=lambda e: e.name):
            if args.grep and args.grep not in entry.name:
                continue
            print(f"{entry.size:>9}  0x{entry.absolute:08X}  {entry.name}")
        return 0

    if args.write_index and not args.name:
        return 0

    if not args.name:
        parser.error("--name is required without --list or --write-index")

    try:
        out, blob = extract(args.archive, args.name, args.out, preserve_path=args.preserve_path)
    except (OSError, ArchiveError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    print(f"{out}: {len(blob)} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
