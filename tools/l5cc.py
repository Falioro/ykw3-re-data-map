"""Level-5 Compression Container (L5CC) decompression (methods 0..4, plus method 5/zlib detection).

Used in `ARC0` header tables (`yw_a.fa`, `yw_lg_en.fa`) and Level-5 subcontainers.
4-byte little-endian header:
- bits 0..2: method (0=raw, 1=LZ10, 2=Huffman 4-bit, 3=Huffman 8-bit, 4=RLE)
- bits 3..31: decompressed size in bytes.

Python 3.10+ stdlib only.
"""

from __future__ import annotations

import struct
import zlib


class L5CCError(ValueError):
    """Truncated L5CC stream, unsupported method, or corrupt bitstream."""


def inspect_l5_header(data: bytes) -> tuple[int, int]:
    """Return `(method, decompressed_size)` from the 4-byte L5CC header."""
    if len(data) < 4:
        raise L5CCError(f"L5CC header too short: {len(data)} bytes")
    header = struct.unpack_from("<I", data, 0)[0]
    return header & 7, header >> 3


def decompress_l5(data: bytes) -> bytes:
    """Decompress an L5CC block (methods 0..4, with zlib/method-5 fallback detection)."""
    method, size = inspect_l5_header(data)
    if size == 0:
        return b""

    if method == 0:
        if len(data) < 4 + size:
            raise L5CCError(f"truncated raw L5CC block: {len(data) - 4} < {size}")
        return data[4 : 4 + size]

    if method == 1:
        out = bytearray()
        i = 4
        while len(out) < size:
            if i >= len(data):
                raise L5CCError("truncated LZ10 stream")
            flags = data[i]
            i += 1
            for bit in range(7, -1, -1):
                if len(out) >= size:
                    break
                if (flags >> bit) & 1:
                    if i + 1 >= len(data):
                        raise L5CCError("truncated LZ10 backreference")
                    pair = (data[i] << 8) | data[i + 1]
                    i += 2
                    length = (pair >> 12) + 3
                    disp = (pair & 0x0FFF) + 1
                    if disp > len(out):
                        raise L5CCError(f"invalid LZ10 displacement {disp} > {len(out)}")
                    for _ in range(length):
                        if len(out) >= size:
                            break
                        out.append(out[-disp])
                else:
                    if i >= len(data):
                        raise L5CCError("truncated LZ10 literal")
                    out.append(data[i])
                    i += 1
        return bytes(out)

    if method in (2, 3):
        if len(data) < 5:
            raise L5CCError("missing Huffman tree")
        tree_size = (data[4] + 1) * 2
        if len(data) < 4 + tree_size:
            raise L5CCError("truncated Huffman tree")
        tree = data[4 : 4 + tree_size]
        pos = 4 + tree_size
        out = bytearray()
        nibbles: list[int] = []
        node = 1
        target = size if method == 3 else size * 2
        while (len(out) if method == 3 else len(nibbles)) < target:
            if pos + 4 > len(data):
                raise L5CCError("truncated Huffman bitstream")
            bits = struct.unpack_from("<I", data, pos)[0]
            pos += 4
            for bit in range(31, -1, -1):
                if (len(out) if method == 3 else len(nibbles)) >= target:
                    break
                bt = (bits >> bit) & 1
                val = tree[node]
                is_leaf = (val & (0x40 if bt else 0x80)) != 0
                nxt = (node & ~1) + ((val & 0x3F) + 1) * 2 + bt
                if nxt >= len(tree):
                    raise L5CCError("Huffman node out of tree bounds")
                if is_leaf:
                    if method == 3:
                        out.append(tree[nxt])
                    else:
                        nibbles.append(tree[nxt])
                    node = 1
                else:
                    node = nxt
        if method == 2:
            for j in range(0, len(nibbles), 2):
                out.append(nibbles[j] | (nibbles[j + 1] << 4))
        return bytes(out)

    if method == 4:
        out = bytearray()
        i = 4
        while len(out) < size:
            if i >= len(data):
                raise L5CCError("truncated RLE stream")
            flag = data[i]
            i += 1
            if flag & 0x80:
                if i >= len(data):
                    raise L5CCError("truncated RLE run")
                count = (flag & 0x7F) + 3
                val = data[i]
                i += 1
                out.extend([val] * min(count, size - len(out)))
            else:
                count = (flag & 0x7F) + 1
                if i + count > len(data):
                    raise L5CCError("truncated RLE literals")
                take = min(count, size - len(out))
                out.extend(data[i : i + take])
                i += count
        return bytes(out)

    if method == 5:
        try:
            raw = zlib.decompress(data[4:])
            if len(raw) == size:
                return raw
        except zlib.error as exc:
            raise L5CCError(f"L5CC method 5 is not valid zlib ({exc})") from exc

    raise L5CCError(f"unknown L5CC method: {method}")
