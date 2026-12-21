"""Inspecteur et comparateur multi-ROMs Yo-kai Watch 3 (NCSD/NCCH/ExeFS/SMDH/RomFS/ARC0).

Reproduit et généralise les vérifications de `docs/21-differences-en-fr.md` et
`docs/22-comparaison-roms-multi-regions.md` pour n'importe quel jeu de dumps `.3ds`
déchiffrés (Europe EN/FR/DE/IT/ES, USA, etc.).

Hygiène (`LEGAL.md`) :
- Aucun fichier du jeu n'est stocké dans le dépôt.
- Les chaînes secrètes de 16 octets propres au SKU (`0x008A7B76..0x008A7B85` et
  `0x008A7BBE..0x008A7BCD`) sont automatiquement caviardées par défaut (`--redact`).

Python 3.10+ stdlib uniquement.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import struct
import sys
import zlib
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

_THIS_DIR = Path(__file__).resolve().parent
if str(_THIS_DIR) not in sys.path:
    sys.path.insert(0, str(_THIS_DIR))

from arc0_extract import (  # noqa: E402
    ARC0_DIR_SIZE,
    ARC0_ENTRY_SIZE,
    ARC0_HEADER_SIZE,
    ARC0_MAGIC,
    ArchiveError,
    _read_cstr,
)
from l5cc import decompress_l5  # noqa: E402
from lzss import (  # noqa: E402
    EXPECTED_BASE_VADDR,
    ExHeaderInfo,
    LZSSError,
    extract_and_verify_code,
    inspect_ncsd_partitions,
)
from romfs_extract import RomFsFile, list_romfs_files  # noqa: E402

CHUNK_SIZE = 4 * 1024 * 1024
CODE_BASE_VADDR = EXPECTED_BASE_VADDR

# Plages de chaînes secrètes SKU 16 o connues dans `.ro` (cf. docs/21-differences-en-fr.md)
REDACTED_SKU_RANGES: tuple[tuple[int, int], ...] = (
    (0x008A7B76, 0x008A7B86),
    (0x008A7BBE, 0x008A7BCE),
)

AGE_RATING_SLOTS: dict[int, str] = {
    0: "CERO",
    1: "ESRB",
    3: "USK",
    4: "PEGI_GEN",
    6: "PEGI_PRT",
    7: "PEGI_BBFC",
    8: "COB",
    9: "GRB",
    10: "CGSRR",
}

SMDH_LANG_SLOTS: dict[int, str] = {
    0: "JP",
    1: "EN",
    2: "FR",
    3: "DE",
    4: "IT",
    5: "ES",
    6: "ZH_CN",
    7: "KO",
    8: "NL",
    9: "PT",
    10: "RU",
    11: "ZH_TW",
}

SMDH_REGION_BITS: tuple[tuple[int, str], ...] = (
    (0x01, "JP"),
    (0x02, "USA"),
    (0x04, "EU"),
    (0x08, "AU"),
    (0x10, "CN"),
    (0x20, "KR"),
    (0x40, "TW"),
)

ADDR_KEY_RE = re.compile(r"^\s*addr:\s*(0x[0-9A-Fa-f]+)\s*$")
YML_KEY_RE = re.compile(r"^\s*([A-Za-z0-9_]+):\s*$")


class RomDiffError(ValueError):
    """Erreur de parsing conteneur, SMDH ou comparaison."""


@dataclass(frozen=True)
class SmdhInfo:
    magic: str
    version: int
    region_lockout: int
    regions: list[str]
    age_ratings: dict[str, int]
    matchmaker_id: int
    matchmaker_bit_id: str
    flags: int
    eula_version: str
    titles: dict[str, dict[str, str]]


@dataclass(frozen=True)
class DiffRange:
    start_vaddr: str
    end_vaddr: str
    file_offset: str
    length: int
    segment: str
    redacted: bool
    base_hex: str
    other_hex: str
    base_ascii: str
    other_ascii: str


def _sha256_slice(path: Path, offset: int, size: int) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        f.seek(offset)
        rem = size
        while rem > 0:
            chunk = f.read(min(CHUNK_SIZE, rem))
            if not chunk:
                raise RomDiffError(f"Unexpected EOF hashing {path} @ 0x{offset:X} (rem={rem})")
            h.update(chunk)
            rem -= len(chunk)
    return h.hexdigest().upper()


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            chunk = f.read(CHUNK_SIZE)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest().upper()


def decode_region_lockout(mask: int) -> list[str]:
    if mask == 0x7FFFFFFF:
        return ["REGION_FREE"]
    return [label for bit, label in SMDH_REGION_BITS if mask & bit]


def parse_smdh(blob: bytes) -> SmdhInfo:
    """Parse les métadonnées d'un `icon.bin` SMDH (taille standard `0x36C0`)."""
    if len(blob) < 0x2030 or blob[:4] != b"SMDH":
        raise RomDiffError(f"Invalid SMDH blob (len={len(blob)}, magic={blob[:4]!r})")

    version = struct.unpack_from("<H", blob, 0x04)[0]
    age_ratings: dict[str, int] = {}
    for idx, label in AGE_RATING_SLOTS.items():
        val = blob[0x2008 + idx]
        if val != 0:
            age_ratings[label] = val

    region_lockout = struct.unpack_from("<I", blob, 0x2018)[0]
    matchmaker_id = struct.unpack_from("<I", blob, 0x201C)[0]
    matchmaker_bit_id = f"0x{struct.unpack_from('<Q', blob, 0x2020)[0]:016X}"
    flags = struct.unpack_from("<I", blob, 0x2028)[0]
    eula_minor, eula_major = blob[0x202C], blob[0x202D]

    titles: dict[str, dict[str, str]] = {}
    for idx, label in SMDH_LANG_SLOTS.items():
        base = 0x08 + idx * 0x200
        short = blob[base : base + 0x80].decode("utf-16-le", errors="replace").split("\x00", 1)[0]
        long = blob[base + 0x80 : base + 0x180].decode("utf-16-le", errors="replace").split("\x00", 1)[0]
        pub = blob[base + 0x180 : base + 0x200].decode("utf-16-le", errors="replace").split("\x00", 1)[0]
        if short or long or pub:
            titles[label] = {"short": short, "long": long, "publisher": pub}

    return SmdhInfo(
        magic="SMDH",
        version=version,
        region_lockout=region_lockout,
        regions=decode_region_lockout(region_lockout),
        age_ratings=age_ratings,
        matchmaker_id=matchmaker_id,
        matchmaker_bit_id=matchmaker_bit_id,
        flags=flags,
        eula_version=f"{eula_major}.{eula_minor}",
        titles=titles,
    )


def _segment_for_vaddr(vaddr: int, exh: ExHeaderInfo | None) -> str:
    if exh is not None:
        if exh.text_vaddr <= vaddr < exh.text_vaddr + exh.text_alloc:
            return ".text"
        if exh.ro_vaddr <= vaddr < exh.ro_vaddr + exh.ro_alloc:
            return ".ro"
        if exh.data_vaddr <= vaddr < exh.data_vaddr + exh.data_alloc:
            return ".data"
    return "unknown"


def _ascii_preview(buf: bytes) -> str:
    return "".join(chr(b) if 0x20 <= b < 0x7F else "." for b in buf)


def _overlaps_redacted(start_vaddr: int, end_vaddr: int) -> bool:
    for r_start, r_end in REDACTED_SKU_RANGES:
        if start_vaddr < r_end and end_vaddr > r_start:
            return True
    return False


def diff_code_buffers(
    base: bytes,
    other: bytes,
    *,
    exh: ExHeaderInfo | None = None,
    merge_gap: int = 0,
    redact: bool = True,
    max_preview: int = 48,
) -> dict[str, Any]:
    """Compare deux buffers `.code` décompressés et regroupe les plages divergentes."""
    common = min(len(base), len(other))
    diff_offsets = [i for i in range(common) if base[i] != other[i]]
    total_diff = len(diff_offsets) + abs(len(base) - len(other))

    raw_ranges: list[tuple[int, int]] = []
    for off in diff_offsets:
        if not raw_ranges or off > raw_ranges[-1][1] + merge_gap:
            raw_ranges.append((off, off + 1))
        else:
            raw_ranges[-1] = (raw_ranges[-1][0], off + 1)

    ranges: list[DiffRange] = []
    seg_counts: Counter[str] = Counter()
    for start, end in raw_ranges:
        sv = CODE_BASE_VADDR + start
        ev = CODE_BASE_VADDR + end
        seg = _segment_for_vaddr(sv, exh)
        seg_counts[seg] += sum(1 for i in range(start, end) if base[i] != other[i])
        is_redacted = redact and _overlaps_redacted(sv, ev)
        if is_redacted:
            b_hex = o_hex = "<REDACTED_SKU_16B>"
            b_asc = o_asc = "<REDACTED_SKU_16B>"
        else:
            b_slice = base[start:min(end, start + max_preview)]
            o_slice = other[start:min(end, start + max_preview)]
            suffix = "..." if (end - start) > max_preview else ""
            b_hex = b_slice.hex().upper() + suffix
            o_hex = o_slice.hex().upper() + suffix
            b_asc = _ascii_preview(b_slice) + suffix
            o_asc = _ascii_preview(o_slice) + suffix
        ranges.append(
            DiffRange(
                start_vaddr=f"0x{sv:08X}",
                end_vaddr=f"0x{ev - 1:08X}",
                file_offset=f"0x{start:06X}",
                length=end - start,
                segment=seg,
                redacted=is_redacted,
                base_hex=b_hex,
                other_hex=o_hex,
                base_ascii=b_asc,
                other_ascii=o_asc,
            )
        )

    return {
        "base_size": len(base),
        "other_size": len(other),
        "same_size": len(base) == len(other),
        "total_diff_bytes": total_diff,
        "segment_diff_bytes": dict(seg_counts),
        "range_count": len(ranges),
        "ranges": [asdict(r) for r in ranges],
    }


def parse_addresses_yml(path: Path) -> list[tuple[str, int]]:
    """Extrait `(nom_symbolique, adresse_int)` depuis `data/addresses.yml` (stdlib)."""
    out: list[tuple[str, int]] = []
    stack: list[tuple[int, str]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        indent = len(line) - len(line.lstrip(" "))
        m_addr = ADDR_KEY_RE.match(line)
        if m_addr:
            label = ".".join(k for _, k in stack) if stack else f"addr_{m_addr.group(1)}"
            out.append((label, int(m_addr.group(1), 16)))
            continue
        m_key = YML_KEY_RE.match(line)
        if m_key:
            key = m_key.group(1)
            while stack and stack[-1][0] >= indent:
                stack.pop()
            stack.append((indent, key))
    return out


def check_addresses_compatibility(
    base_code: bytes,
    other_code: bytes,
    addresses_yml: Path,
    *,
    window: int = 16,
) -> dict[str, Any]:
    """Vérifie la correspondance exacte d'une fenêtre locale autour de chaque adresse."""
    entries = parse_addresses_yml(addresses_yml)
    exact = 0
    bss_only = 0
    mismatches: list[dict[str, Any]] = []
    for name, addr in entries:
        off = addr - CODE_BASE_VADDR
        if off < 0 or off >= len(base_code):
            bss_only += 1
            continue
        end = min(off + window, len(base_code), len(other_code))
        if len(base_code) == len(other_code) and base_code[off:end] == other_code[off:end]:
            exact += 1
        else:
            mismatches.append(
                {
                    "symbol": name,
                    "addr": f"0x{addr:08X}",
                    "window_len": end - off,
                }
            )
    in_image = exact + len(mismatches)
    return {
        "total_entries": len(entries),
        "in_code_image": in_image,
        "bss_or_out_of_image": bss_only,
        "exact_match": exact,
        "mismatch_count": len(mismatches),
        "mismatches": mismatches,
        "compatible_exact": len(mismatches) == 0 and len(base_code) == len(other_code),
    }


def read_arc0_index_from_rom(
    rom_path: Path,
    arc0_abs_offset: int,
    arc0_size: int,
) -> dict[str, tuple[int, int]]:
    """Lit la table ARC0 directement depuis une `.3ds` -> `{chemin: (taille, abs_offset_rom)}`."""
    with rom_path.open("rb") as f:
        f.seek(arc0_abs_offset)
        hdr = f.read(ARC0_HEADER_SIZE)
        if len(hdr) < ARC0_HEADER_SIZE or hdr[:4] != ARC0_MAGIC:
            raise ArchiveError(f"Invalid ARC0 magic at 0x{arc0_abs_offset:X}: {hdr[:4]!r}")
        dirs_off, dh_off, ent_off, names_off, data_off, dir_word, file_count = struct.unpack_from(
            "<7I", hdr, 4
        )
        dir_count = dir_word & 0xFFFF
        if data_off > arc0_size:
            raise ArchiveError("ARC0 data_off exceeds file size")

        def read_dec(start: int, end: int) -> bytes:
            f.seek(arc0_abs_offset + start)
            blob = f.read(end - start)
            return decompress_l5(blob)

        dirs_buf = read_dec(dirs_off, dh_off)
        entries_buf = read_dec(ent_off, names_off)
        names_buf = read_dec(names_off, data_off)

    out: dict[str, tuple[int, int]] = {}
    for d in range(dir_count):
        dir_crc, _, _, first_file, fcnt, fnames_off, dname_off = struct.unpack_from(
            "<IHHHHII", dirs_buf, d * ARC0_DIR_SIZE
        )
        dname_raw = _read_cstr(names_buf, dname_off)
        if dir_crc == 0xFFFFFFFF and dname_raw:
            continue
        dname = dname_raw.decode("cp932", errors="replace")
        for idx in range(first_file, first_file + fcnt):
            _fcrc, name_off, rel_off, size = struct.unpack_from(
                "<4I", entries_buf, idx * ARC0_ENTRY_SIZE
            )
            fname_raw = _read_cstr(names_buf, fnames_off + name_off)
            full_name = dname + fname_raw.decode("cp932", errors="replace")
            out[full_name] = (size, arc0_abs_offset + data_off + rel_off)
    return out


def compare_arc0_in_roms(
    base_rom: Path,
    base_file: RomFsFile,
    other_rom: Path,
    other_file: RomFsFile,
    *,
    max_samples: int = 100,
) -> dict[str, Any]:
    """Compare deux archives ARC0 situées dans deux `.3ds` entrée par entrée (streaming)."""
    idx_b = read_arc0_index_from_rom(base_rom, base_file.abs_offset_3ds, base_file.size)
    idx_o = read_arc0_index_from_rom(other_rom, other_file.abs_offset_3ds, other_file.size)

    keys_b = set(idx_b)
    keys_o = set(idx_o)
    added = sorted(keys_o - keys_b)
    removed = sorted(keys_b - keys_o)
    common = sorted(keys_b & keys_o)

    identical = 0
    modified_size: list[dict[str, Any]] = []
    modified_content: list[dict[str, Any]] = []
    ext_counter_mod: Counter[str] = Counter()
    dir_counter_mod: Counter[str] = Counter()

    with base_rom.open("rb") as fb, other_rom.open("rb") as fo:
        for name in common:
            sz_b, off_b = idx_b[name]
            sz_o, off_o = idx_o[name]
            if sz_b != sz_o:
                ext = Path(name).suffix.lower() or "<noext>"
                top_dir = "/".join(name.split("/")[:3])
                ext_counter_mod[ext] += 1
                dir_counter_mod[top_dir] += 1
                modified_size.append({"path": name, "base_size": sz_b, "other_size": sz_o})
                continue
            rem = sz_b
            fb.seek(off_b)
            fo.seek(off_o)
            same = True
            while rem > 0:
                step = min(1024 * 1024, rem)
                cb = fb.read(step)
                co = fo.read(step)
                if cb != co:
                    same = False
                    break
                rem -= len(cb)
            if same:
                identical += 1
            else:
                ext = Path(name).suffix.lower() or "<noext>"
                top_dir = "/".join(name.split("/")[:3])
                ext_counter_mod[ext] += 1
                dir_counter_mod[top_dir] += 1
                modified_content.append({"path": name, "size": sz_b})

    return {
        "base_path": base_file.romfs_path,
        "other_path": other_file.romfs_path,
        "base_entries": len(idx_b),
        "other_entries": len(idx_o),
        "common_entries": len(common),
        "identical_entries": identical,
        "added_count": len(added),
        "removed_count": len(removed),
        "modified_size_count": len(modified_size),
        "modified_content_count": len(modified_content),
        "modified_by_ext": dict(ext_counter_mod.most_common()),
        "modified_by_dir": dict(dir_counter_mod.most_common(25)),
        "added_sample": added[:max_samples],
        "removed_sample": removed[:max_samples],
        "modified_size_sample": modified_size[:max_samples],
        "modified_content_sample": modified_content[:max_samples],
    }


def _read_plain_strings(plain_blob: bytes) -> list[str]:
    return [s.decode("ascii") for s in re.findall(rb"[ -~]{4,}", plain_blob)]


def inspect_rom(
    rom_path: Path,
    *,
    dump_exefs: Path | None = None,
    hash_rom: bool = False,
    hash_extra_partitions: bool = True,
    hash_romfs_key_files: bool = True,
) -> tuple[dict[str, Any], bytes, list[RomFsFile]]:
    """Inspecte intégralement une ROM `.3ds` déchiffrée."""
    rom_size = rom_path.stat().st_size
    raw_code, code_bin, parts, exh, exefs_meta = extract_and_verify_code(rom_path)

    with rom_path.open("rb") as f:
        f.seek(0x108)
        media_id = f.read(8)[::-1].hex().upper()

        p0_off = parts[0].offset
        f.seek(p0_off + 0x108)
        title_id = f.read(8)[::-1].hex().upper()
        f.seek(p0_off + 0x110)
        maker_code = f.read(2).decode("ascii", errors="replace")
        ncch_version = struct.unpack("<H", f.read(2))[0]
        f.seek(p0_off + 0x118)
        program_id = f.read(8)[::-1].hex().upper()
        f.seek(p0_off + 0x150)
        product_code = f.read(16).split(b"\x00", 1)[0].decode("ascii", errors="replace")

        f.seek(p0_off + 0x190)
        plain_off_u, plain_sz_u = struct.unpack("<II", f.read(8))
        logo_off_u, logo_sz_u = struct.unpack("<II", f.read(8))
        f.seek(p0_off + 0x1B0)
        romfs_off_u, romfs_sz_u = struct.unpack("<II", f.read(8))

        f.seek(p0_off + 0x200)
        exheader_blob = f.read(0x800)

        logo_blob = b""
        if logo_sz_u:
            f.seek(p0_off + logo_off_u * 0x200)
            logo_blob = f.read(logo_sz_u * 0x200)
        plain_blob = b""
        if plain_sz_u:
            f.seek(p0_off + plain_off_u * 0x200)
            plain_blob = f.read(plain_sz_u * 0x200)

        sections_blobs: dict[str, bytes] = {}
        for sec in exefs_meta["sections"]:  # type: ignore[index]
            s_off = int(sec["abs_offset"], 16)
            s_sz = int(sec["size"])
            f.seek(s_off)
            sections_blobs[sec["name"]] = f.read(s_sz)

    used_end = max(p.offset + p.size for p in parts)
    part_dicts: list[dict[str, Any]] = []
    for p in parts:
        pd = asdict(p)
        pd["offset_hex"] = f"0x{p.offset:08X}"
        pd["size_hex"] = f"0x{p.size:08X}"
        if hash_extra_partitions and p.index != 0:
            pd["sha256"] = _sha256_slice(rom_path, p.offset, p.size)
        part_dicts.append(pd)

    smdh_dict: dict[str, Any] | None = None
    if "icon" in sections_blobs:
        smdh_dict = asdict(parse_smdh(sections_blobs["icon"]))

    if dump_exefs is not None:
        dump_exefs.mkdir(parents=True, exist_ok=True)
        (dump_exefs / "exheader.bin").write_bytes(exheader_blob)
        if logo_blob:
            (dump_exefs / "logo.bin").write_bytes(logo_blob)
        if plain_blob:
            (dump_exefs / "plain.bin").write_bytes(plain_blob)
        if "icon" in sections_blobs:
            (dump_exefs / "icon.bin").write_bytes(sections_blobs["icon"])
        if "banner" in sections_blobs:
            (dump_exefs / "banner.bin").write_bytes(sections_blobs["banner"])
        (dump_exefs / "code_compressed.bin").write_bytes(raw_code)
        (dump_exefs / "code.bin").write_bytes(code_bin)

    ivfc, romfs_files = list_romfs_files(rom_path)
    key_files_info: list[dict[str, Any]] = []
    bcstm_count = 0
    for rf in romfs_files:
        low = rf.romfs_path.lower()
        if low.endswith(".bcstm"):
            bcstm_count += 1
        is_key = (
            low in ("/yw_a.fa",)
            or low.startswith("/yw_lg_")
            or low.endswith(".bcsar")
            or low.endswith(".moflex")
        )
        if is_key:
            entry: dict[str, Any] = {
                "path": rf.romfs_path,
                "size": rf.size,
                "abs_offset_hex": f"0x{rf.abs_offset_3ds:09X}",
            }
            if hash_romfs_key_files:
                entry["sha256"] = _sha256_slice(rom_path, rf.abs_offset_3ds, rf.size)
            if low.endswith(".fa"):
                try:
                    with rom_path.open("rb") as f:
                        f.seek(rf.abs_offset_3ds)
                        ah = f.read(ARC0_HEADER_SIZE)
                    if ah[:4] == ARC0_MAGIC:
                        _, _, _, _, _, dir_word, file_count = struct.unpack_from("<7I", ah, 4)
                        entry["arc0_dir_count"] = dir_word & 0xFFFF
                        entry["arc0_file_count"] = file_count
                except OSError:
                    pass
            key_files_info.append(entry)

    # Extraire les chaînes clés dans `.code` (lang/sound/rom)
    lang_refs = sorted(set(m.decode("ascii") for m in re.findall(rb"yw_lg_[a-z]{2}", code_bin)))
    sound_refs = sorted(
        set(m.decode("ascii") for m in re.findall(rb"snd/product/yw_sound_[a-z]{2}\.bcsar", code_bin))
    )

    info: dict[str, Any] = {
        "file_name": rom_path.name,
        "rom_size": rom_size,
        "used_end": used_end,
        "used_end_hex": f"0x{used_end:08X}",
        "rom_sha256": _sha256_file(rom_path) if hash_rom else None,
        "media_id": media_id,
        "product_code": product_code,
        "title_id": title_id,
        "program_id": program_id,
        "maker_code": maker_code,
        "ncch_version": ncch_version,
        "partitions": part_dicts,
        "regions": {
            "logo_offset_hex": f"0x{p0_off + logo_off_u * 0x200:08X}",
            "logo_size": logo_sz_u * 0x200,
            "logo_sha256": hashlib.sha256(logo_blob).hexdigest().upper() if logo_blob else None,
            "plain_offset_hex": f"0x{p0_off + plain_off_u * 0x200:08X}",
            "plain_size": plain_sz_u * 0x200,
            "plain_sha256": hashlib.sha256(plain_blob).hexdigest().upper() if plain_blob else None,
            "plain_strings": _read_plain_strings(plain_blob),
            "exefs_offset_hex": f"0x{int(exefs_meta['exefs_offset_abs']):08X}",
            "exefs_size": int(exefs_meta["exefs_size"]),
            "romfs_offset_hex": f"0x{p0_off + romfs_off_u * 0x200:08X}",
            "romfs_size": romfs_sz_u * 0x200,
            "exheader_sha256": hashlib.sha256(exheader_blob).hexdigest().upper(),
        },
        "exheader": {
            "name": exh.name,
            "compress_exefs_code": exh.compress_exefs_code,
            "text_vaddr": f"0x{exh.text_vaddr:08X}",
            "text_size": exh.text_size,
            "text_size_hex": f"0x{exh.text_size:X}",
            "text_pages": exh.text_pages,
            "ro_vaddr": f"0x{exh.ro_vaddr:08X}",
            "ro_size": exh.ro_size,
            "ro_size_hex": f"0x{exh.ro_size:X}",
            "ro_pages": exh.ro_pages,
            "data_vaddr": f"0x{exh.data_vaddr:08X}",
            "data_size": exh.data_size,
            "data_size_hex": f"0x{exh.data_size:X}",
            "data_pages": exh.data_pages,
            "bss_size": exh.bss_size,
            "bss_size_hex": f"0x{exh.bss_size:X}",
            "stack_size": exh.stack_size,
            "save_data_size": exh.save_data_size,
            "extdata_id": exh.extdata_id,
        },
        "exefs_sections": exefs_meta["sections"],
        "code": {
            "compressed_size": len(raw_code),
            "compressed_sha256": hashlib.sha256(raw_code).hexdigest().upper(),
            "decompressed_size": len(code_bin),
            "decompressed_size_hex": f"0x{len(code_bin):X}",
            "decompressed_sha256": hashlib.sha256(code_bin).hexdigest().upper(),
            "lang_refs": lang_refs,
            "sound_refs": sound_refs,
        },
        "smdh": smdh_dict,
        "romfs": {
            "file_count": len(romfs_files),
            "bcstm_count": bcstm_count,
            "key_files": key_files_info,
        },
    }
    return info, code_bin, romfs_files


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Inspecteur et comparateur multi-ROMs Yo-kai Watch 3 (.3ds déchiffrées)"
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_ins = sub.add_parser("inspect", help="Inspecte une ROM .3ds")
    p_ins.add_argument("rom", type=Path)
    p_ins.add_argument("--dump-exefs", type=Path, default=None)
    p_ins.add_argument("--hash-rom", action="store_true")
    p_ins.add_argument("--json", action="store_true")

    p_cmp = sub.add_parser("compare", help="Compare une ou plusieurs ROMs à une référence")
    p_cmp.add_argument("base", type=Path, help="ROM de référence (ex. CTR-P-ALZP)")
    p_cmp.add_argument("others", nargs="+", type=Path, help="Autres ROMs .3ds à comparer")
    p_cmp.add_argument("--dump-dir", type=Path, default=None, help="Dossier hors dépôt pour ExeFS/code.bin")
    p_cmp.add_argument("--addresses", type=Path, default=None, help="Chemin vers data/addresses.yml")
    p_cmp.add_argument("--hash-rom", action="store_true")
    p_cmp.add_argument("--no-redact", action="store_true", help="Ne pas caviarder les plages SKU 16 o")
    p_cmp.add_argument("--json-out", type=Path, default=None)

    args = parser.parse_args(argv)

    if args.cmd == "inspect":
        info, _, _ = inspect_rom(args.rom, dump_exefs=args.dump_exefs, hash_rom=args.hash_rom)
        if args.json:
            print(json.dumps(info, indent=2, ensure_ascii=False))
        else:
            print(f"{info['product_code']} | {info['title_id']} | {info['file_name']}")
            print(f"  used_end: {info['used_end_hex']} | code: {info['code']['decompressed_size_hex']} ({info['code']['decompressed_sha256'][:12]}...)")
            print(f"  romfs: {info['romfs']['file_count']} files | lang={info['code']['lang_refs']}")
        return 0

    if args.cmd == "compare":
        redact = not args.no_redact
        base_dump = (args.dump_dir / "base") if args.dump_dir else None
        base_info, base_code, base_romfs = inspect_rom(
            args.base, dump_exefs=base_dump, hash_rom=args.hash_rom
        )
        base_exh = None
        # Re-read ExHeader object for segment naming
        from lzss import read_exheader_info
        base_exh = read_exheader_info(args.base, int(base_info["partitions"][0]["offset"]))

        base_romfs_map = {rf.romfs_path: rf for rf in base_romfs}
        base_key_map = {kf["path"]: kf for kf in base_info["romfs"]["key_files"]}

        report: dict[str, Any] = {
            "base": base_info,
            "comparisons": [],
        }

        for other_path in args.others:
            slug = re.sub(r"[^a-zA-Z0-9]+", "_", other_path.stem).strip("_").lower()
            other_dump = (args.dump_dir / slug) if args.dump_dir else None
            o_info, o_code, o_romfs = inspect_rom(
                other_path, dump_exefs=other_dump, hash_rom=args.hash_rom
            )
            o_romfs_map = {rf.romfs_path: rf for rf in o_romfs}
            o_key_map = {kf["path"]: kf for kf in o_info["romfs"]["key_files"]}

            code_diff = diff_code_buffers(base_code, o_code, exh=base_exh, redact=redact)
            addr_compat = (
                check_addresses_compatibility(base_code, o_code, args.addresses)
                if args.addresses and args.addresses.is_file()
                else None
            )

            common_paths = sorted(set(base_romfs_map) & set(o_romfs_map))
            base_only = sorted(set(base_romfs_map) - set(o_romfs_map))
            other_only = sorted(set(o_romfs_map) - set(base_romfs_map))

            # Comparer /yw_a.fa
            yw_a_diff: dict[str, Any] | None = None
            if "/yw_a.fa" in base_key_map and "/yw_a.fa" in o_key_map:
                same_sha = base_key_map["/yw_a.fa"].get("sha256") == o_key_map["/yw_a.fa"].get("sha256")
                yw_a_diff = {"identical_sha256": same_sha}
                if not same_sha:
                    yw_a_diff["arc0_diff"] = compare_arc0_in_roms(
                        args.base, base_romfs_map["/yw_a.fa"], other_path, o_romfs_map["/yw_a.fa"]
                    )

            # Comparer /yw_lg_en.fa si présent des deux côtés
            yw_lg_en_diff: dict[str, Any] | None = None
            if "/yw_lg_en.fa" in base_key_map and "/yw_lg_en.fa" in o_key_map:
                same_sha = (
                    base_key_map["/yw_lg_en.fa"].get("sha256") == o_key_map["/yw_lg_en.fa"].get("sha256")
                )
                yw_lg_en_diff = {"identical_sha256": same_sha}
                if not same_sha:
                    yw_lg_en_diff["arc0_diff"] = compare_arc0_in_roms(
                        args.base,
                        base_romfs_map["/yw_lg_en.fa"],
                        other_path,
                        o_romfs_map["/yw_lg_en.fa"],
                    )

            comp = {
                "info": o_info,
                "code_diff": code_diff,
                "addresses_yml": addr_compat,
                "romfs_diff": {
                    "common_count": len(common_paths),
                    "base_only_count": len(base_only),
                    "other_only_count": len(other_only),
                    "base_only_non_bcstm": [p for p in base_only if not p.lower().endswith(".bcstm")],
                    "other_only_non_bcstm": [p for p in other_only if not p.lower().endswith(".bcstm")],
                    "yw_a": yw_a_diff,
                    "yw_lg_en": yw_lg_en_diff,
                },
            }
            report["comparisons"].append(comp)
            print(
                f"[CMP] {o_info['product_code']} ({o_info['title_id']}) vs {base_info['product_code']}: "
                f"code_diff={code_diff['total_diff_bytes']} B ({code_diff['range_count']} ranges), "
                f"yw_a_same={yw_a_diff['identical_sha256'] if yw_a_diff else None}, "
                f"romfs={o_info['romfs']['file_count']} (common={len(common_paths)})"
            )

        if args.json_out:
            args.json_out.parent.mkdir(parents=True, exist_ok=True)
            args.json_out.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
            print(f"Report written to {args.json_out}")
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
