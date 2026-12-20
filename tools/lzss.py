"""Extract and decompress `.code` from an unencrypted 3DS NCSD/NCCH ROM.

Performs pre-checks required for YKW3 Phase 1:
- NCSD magic (`NCSD` at `0x100`) and partition table across all present slots;
- NCCH crypto flags (`NCCH+0x188..0x18F`, specifically `+0x18F`:
  bit `0x04` = `NoCrypto`, bit `0x01` = `FixedCryptoKey`), failing fast if encrypted;
- ExHeader (`+0x200` from NCCH0) `CompressExefsCode` flag (`ExHeader+0x0D` bit `0x01`),
  running 3DS reverse-LZSS when `1` or copying raw `.code` directly when `0`;
- ExeFS header SHA-256 verification against the raw `.code` section;
- ExHeader segment page sum (`(text_pages + ro_pages + data_pages) * 0x1000 == len(code)`)
  and virtual address contiguity starting at `0x00100000`.

Python 3.10+ stdlib only.
"""

from __future__ import annotations

import argparse
import hashlib
import struct
import sys
from dataclasses import dataclass
from pathlib import Path

FOOTER_SIZE = 8
PAGE_SIZE = 0x1000
EXPECTED_BASE_VADDR = 0x00100000


class LZSSError(ValueError):
    """Invalid NCSD/NCCH/ExeFS container, encrypted partition, or corrupt LZSS stream."""


@dataclass(frozen=True)
class PartitionCryptoInfo:
    index: int
    partition_id: str
    offset: int
    size: int
    flags_hex: str
    no_crypto: bool
    fixed_key: bool
    encrypted: bool


@dataclass(frozen=True)
class ExHeaderInfo:
    name: str
    compress_exefs_code: bool
    compress_flag_offset_abs: int
    text_vaddr: int
    text_pages: int
    text_size: int
    ro_vaddr: int
    ro_pages: int
    ro_size: int
    data_vaddr: int
    data_pages: int
    data_size: int
    bss_size: int
    stack_size: int
    save_data_size: int
    extdata_id: str

    @property
    def text_alloc(self) -> int:
        return self.text_pages * PAGE_SIZE

    @property
    def ro_alloc(self) -> int:
        return self.ro_pages * PAGE_SIZE

    @property
    def data_alloc(self) -> int:
        return self.data_pages * PAGE_SIZE

    @property
    def total_alloc(self) -> int:
        return self.text_alloc + self.ro_alloc + self.data_alloc

    @property
    def vaddr_contiguous(self) -> bool:
        return (
            self.text_vaddr == EXPECTED_BASE_VADDR
            and self.ro_vaddr == self.text_vaddr + self.text_alloc
            and self.data_vaddr == self.ro_vaddr + self.ro_alloc
        )


def decompressed_size(data: bytes) -> int:
    """Return uncompressed size declared in the 8-byte 3DS reverse-LZSS footer."""
    if len(data) < FOOTER_SIZE:
        raise LZSSError(f"LZSS stream too short: {len(data)} bytes (need >= {FOOTER_SIZE})")
    delta = struct.unpack_from("<I", data, len(data) - 4)[0]
    return delta + len(data)


def decompress(data: bytes) -> bytes:
    """Decompress a 3DS reverse-LZSS `.code` stream."""
    if len(data) < FOOTER_SIZE:
        raise LZSSError(f"LZSS stream too short: {len(data)} bytes")

    dec_size = decompressed_size(data)
    top_bottom = struct.unpack_from("<I", data, len(data) - 8)[0]
    top = (top_bottom >> 24) & 0xFF
    bottom = top_bottom & 0xFFFFFF
    if top > len(data) or bottom > len(data) or top > bottom:
        raise LZSSError(
            f"inconsistent LZSS footer: top={top}, bottom={bottom}, size={len(data)}"
        )

    out = bytearray(dec_size)
    out[: len(data)] = data

    o = dec_size
    index = len(data) - top
    stop = len(data) - bottom

    while index > stop:
        index -= 1
        control = data[index]
        for _ in range(8):
            if index <= stop or index <= 0 or o <= 0:
                break
            if control & 0x80:
                if index < 2:
                    raise LZSSError(f"truncated LZSS backreference at index {index}")
                index -= 2
                segment = data[index] | (data[index + 1] << 8)
                length = ((segment >> 12) & 0x0F) + 3
                offset = (segment & 0x0FFF) + 2
                if o < length:
                    raise LZSSError(f"copy length {length} exceeds remaining output {o}")
                for _ in range(length):
                    if o + offset >= dec_size:
                        raise LZSSError(
                            f"backreference out of bounds: {o + offset} >= {dec_size}"
                        )
                    byte = out[o + offset]
                    o -= 1
                    out[o] = byte
            else:
                if o < 1:
                    raise LZSSError("literal write past start of output buffer")
                index -= 1
                o -= 1
                out[o] = data[index]
            control = (control << 1) & 0xFF

    return bytes(out)


def inspect_ncsd_partitions(rom_path: str | Path) -> list[PartitionCryptoInfo]:
    """Inspect NCSD partition table and NCCH crypto flags (`NCCH+0x18F`)."""
    out: list[PartitionCryptoInfo] = []
    with open(rom_path, "rb") as f:
        f.seek(0x100)
        if f.read(4) != b"NCSD":
            raise LZSSError("Not an NCSD (.3ds) file: missing 'NCSD' magic at 0x100")
        f.seek(0x120)
        part_table = struct.unpack("<16I", f.read(64))
        f.seek(0x190)
        part_ids = [f.read(8)[::-1].hex() for _ in range(8)]

        for idx in range(8):
            off_u = part_table[2 * idx]
            sz_u = part_table[2 * idx + 1]
            if sz_u == 0:
                continue
            off = off_u * 0x200
            sz = sz_u * 0x200
            f.seek(off + 0x100)
            if f.read(4) != b"NCCH":
                raise LZSSError(f"Partition {idx} at 0x{off:X} missing 'NCCH' magic at +0x100")
            f.seek(off + 0x188)
            flags = f.read(8)
            f18f = flags[7]
            no_crypto = bool(f18f & 0x04)
            fixed_key = bool(f18f & 0x01)
            out.append(
                PartitionCryptoInfo(
                    index=idx,
                    partition_id=part_ids[idx],
                    offset=off,
                    size=sz,
                    flags_hex=flags.hex().upper(),
                    no_crypto=no_crypto,
                    fixed_key=fixed_key,
                    encrypted=not no_crypto,
                )
            )
    if not out or out[0].index != 0:
        raise LZSSError("NCSD Partition 0 is absent")
    return out


def read_exheader_info(rom_path: str | Path, part0_offset: int = 0x4000) -> ExHeaderInfo:
    """Read and validate Partition 0 ExHeader (`part0_offset + 0x200`)."""
    with open(rom_path, "rb") as f:
        f.seek(part0_offset + 0x180)
        exh_size = struct.unpack("<I", f.read(4))[0]
        if exh_size < 0x400:
            raise LZSSError(f"ExHeader size too small: 0x{exh_size:X}")
        exh_abs = part0_offset + 0x200
        f.seek(exh_abs)
        exh = f.read(0x400)
        if len(exh) != 0x400:
            raise LZSSError("Truncated ExHeader")

    name = exh[0:8].split(b"\x00", 1)[0].decode("ascii", errors="replace")
    compress_flag = bool(exh[0x0D] & 0x01)
    text_vaddr, text_pages, text_size = struct.unpack_from("<3I", exh, 0x10)
    stack_size = struct.unpack_from("<I", exh, 0x1C)[0]
    ro_vaddr, ro_pages, ro_size = struct.unpack_from("<3I", exh, 0x20)
    data_vaddr, data_pages, data_size = struct.unpack_from("<3I", exh, 0x30)
    bss_size = struct.unpack_from("<I", exh, 0x3C)[0]
    save_data_size = struct.unpack_from("<Q", exh, 0x1C0)[0]
    extdata_id = f"0x{struct.unpack_from('<Q', exh, 0x220)[0]:016x}"

    return ExHeaderInfo(
        name=name,
        compress_exefs_code=compress_flag,
        compress_flag_offset_abs=exh_abs + 0x0D,
        text_vaddr=text_vaddr,
        text_pages=text_pages,
        text_size=text_size,
        ro_vaddr=ro_vaddr,
        ro_pages=ro_pages,
        ro_size=ro_size,
        data_vaddr=data_vaddr,
        data_pages=data_pages,
        data_size=data_size,
        bss_size=bss_size,
        stack_size=stack_size,
        save_data_size=save_data_size,
        extdata_id=extdata_id,
    )


def extract_and_verify_code(
    rom_path: str | Path,
) -> tuple[bytes, bytes, list[PartitionCryptoInfo], ExHeaderInfo, dict[str, object]]:
    """Pre-check crypto, extract raw `.code`, verify ExeFS SHA-256, and conditionally decompress."""
    parts = inspect_ncsd_partitions(rom_path)
    p0 = parts[0]
    if p0.encrypted:
        raise LZSSError(
            f"Partition 0 at 0x{p0.offset:X} is encrypted "
            f"(NCCH+0x18F NoCrypto=False, FixedKey={p0.fixed_key}); cannot extract statically"
        )

    exh = read_exheader_info(rom_path, p0.offset)

    with open(rom_path, "rb") as f:
        f.seek(p0.offset + 0x1A0)
        exefs_off_u, exefs_sz_u = struct.unpack("<II", f.read(8))
        exefs_abs = p0.offset + exefs_off_u * 0x200
        f.seek(exefs_abs)
        exefs_hdr = f.read(0x200)

        sections = []
        raw_code: bytes | None = None
        code_hash_ok = False
        for idx in range(10):
            sname_raw = exefs_hdr[idx * 16 : idx * 16 + 8].rstrip(b"\x00")
            if not sname_raw:
                continue
            sname = sname_raw.decode("ascii", errors="replace")
            rel_off, sz = struct.unpack_from("<II", exefs_hdr, idx * 16 + 8)
            expected_sha = exefs_hdr[0x200 - (idx + 1) * 32 : 0x200 - idx * 32].hex().upper()
            abs_off = exefs_abs + 0x200 + rel_off
            f.seek(abs_off)
            blob = f.read(sz)
            if len(blob) != sz:
                raise LZSSError(f"Truncated ExeFS section {sname!r}")
            actual_sha = hashlib.sha256(blob).hexdigest().upper()
            matches = actual_sha == expected_sha
            sections.append(
                {
                    "name": sname,
                    "rel_offset": f"0x{rel_off:x}",
                    "abs_offset": f"0x{abs_off:x}",
                    "size": sz,
                    "sha256": actual_sha,
                    "header_sha256": expected_sha,
                    "header_sha256_matches": matches,
                }
            )
            if sname == ".code":
                raw_code = blob
                code_hash_ok = matches

    if raw_code is None:
        raise LZSSError("'.code' section not found in Partition 0 ExeFS")
    if not code_hash_ok:
        raise LZSSError("ExeFS header SHA-256 mismatch for raw '.code'")

    if exh.compress_exefs_code:
        code_bin = decompress(raw_code)
    else:
        code_bin = raw_code

    if len(code_bin) != exh.total_alloc:
        raise LZSSError(
            f"Decompressed .code size {len(code_bin)} (0x{len(code_bin):X}) != "
            f"ExHeader page alloc sum {exh.total_alloc} (0x{exh.total_alloc:X})"
        )
    if not exh.vaddr_contiguous:
        raise LZSSError(
            f"ExHeader segment virtual addresses are not contiguous from 0x{EXPECTED_BASE_VADDR:08X}"
        )

    meta: dict[str, object] = {
        "exefs_offset_abs": exefs_abs,
        "exefs_size": exefs_sz_u * 0x200,
        "sections": sections,
        "code_exefs_header_sha256_matches": code_hash_ok,
    }
    return raw_code, code_bin, parts, exh, meta


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify NCCH crypto and extract/decompress .code")
    parser.add_argument("rom", type=Path, help="Path to unencrypted .3ds NCSD ROM")
    parser.add_argument("-o", "--output", type=Path, help="Output path for decompressed code.bin")
    parser.add_argument(
        "--compressed-out",
        type=Path,
        help="Optional output path for raw ExeFS .code (code_compressed.bin)",
    )
    args = parser.parse_args(argv)

    try:
        raw_code, code_bin, parts, exh, meta = extract_and_verify_code(args.rom)
    except (OSError, LZSSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    print(f"ExHeader name={exh.name!r}, CompressExefsCode={exh.compress_exefs_code}")
    print(f"Partitions verified: {len(parts)} (Part 0 NoCrypto={parts[0].no_crypto})")
    print(f".code compressed   : {len(raw_code):,} B (0x{len(raw_code):X})")
    print(f".code decompressed : {len(code_bin):,} B (0x{len(code_bin):X})")
    print(f"ExeFS SHA-256 ok   : {meta['code_exefs_header_sha256_matches']}")
    print(f"ExHeader contiguous: {exh.vaddr_contiguous}, sum==code: {len(code_bin) == exh.total_alloc}")

    if args.compressed_out:
        args.compressed_out.parent.mkdir(parents=True, exist_ok=True)
        args.compressed_out.write_bytes(raw_code)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_bytes(code_bin)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
