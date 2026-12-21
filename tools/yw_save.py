"""Utilitaires de sauvegarde (`YWCipher` & AES-128) pour Yo-kai Watch 3 (`head.yw`, `sys1.yw`, `game%d.yw`).

Preuves vérifiées sur `work/code.bin` (`CTR-P-ALZP`, base ARM32 `0x00100000`) et sur un vrai
dump de sauvegarde Azahar (`head.yw` `420` o, `sys1.yw` `188` o, `game1.yw` `113 856` o) :
- `head.yw` (`420` o = `412` o chiffrés + pied `(crc32_enc, seed)` de `8` o) : déchiffré **bit-à-bit**
  via **`YWCipher`** :
  - `ODD_PRIMES[256]` (`u16`, `3..1621`) @ `.ro 0x008A752E`.
  - Seeder Xorshift128 (`0x6C078965`, `range(3)`, `state[3]` fixe `0x03DF95B3`) @ `0x00779D48`.
  - Initialisation S-box (`0x1000` tours, `r = next % 0x10000`, swap indirect `sbox[sbox[a]], sbox[sbox[b]]`) @ `0x00777234`.
  - Flux XOR `decrypt` @ `0x00213E64` / `encrypt` @ `0x00213F00` (CRC-32 @ `0x001FE988`).
  - En clair : en-tête `0xFFFE`, noms UTF-8 des 2 protagonistes à `0x20` et `0x38`, pied `0xFFFE`.
- `sys1.yw` (`188` o = `0xBC`) : conteneur non chiffré (`0xFFFE` en tête et pied, CRC-32 `sys1[:-8]` à `-0x08`).
- `game1.yw` (`113 856` o = `0x1BCC0`) : nonce AES-128-CCM de `12` o à `0x00..0x0C` + `4` o nuls (`0x0C..0x10`)
  + flux chiffré. Aucune clé propriétaire n'est incluse dans ce dépôt.
- AES-128 vtable @ `0x008D723C` (`init=0x0084E834`, `encrypt=0x0084E8FC`, `decrypt=0x0084EBD4`,
  wrappers `0x0031DCAC`/`0x0031DDA4`, S-box @ `0x008AD530`).

Python 3.10+ stdlib uniquement.
"""

from __future__ import annotations

import argparse
import json
import struct
import zlib
from pathlib import Path
from typing import Any

# Adresses vérifiées dans work/code.bin YKW3 (CTR-P-ALZP)
AES_SBOX_ADDR = 0x008AD530
AES_KEY_EXPAND_ADDR = 0x0084E888
AES_ENCRYPT_BLOCK_ADDR = 0x0084E8FC
AES_DECRYPT_BLOCK_ADDR = 0x0084EBD4
AES_VTABLE_ADDR = 0x008D723C
YWCIPHER_ODD_PRIMES_ADDR = 0x008A752E
YWCIPHER_INIT_ADDR = 0x00777234
YWCIPHER_DECRYPT_ADDR = 0x00213E64
YWCIPHER_ENCRYPT_ADDR = 0x00213F00
SAVE_MGR_PTR_ADDR = 0x009061C4
SAVE_HEAD_STR_ADDR = 0x0052166C
SAVE_GAME_FMT_ADDR = 0x0059A978

ODD_PRIMES = (
       3,    5,    7,   11,   13,   17,   19,   23,   29,   31,   37,   41,   43,   47,   53,   59,
      61,   67,   71,   73,   79,   83,   89,   97,  101,  103,  107,  109,  113,  127,  131,  137,
     139,  149,  151,  157,  163,  167,  173,  179,  181,  191,  193,  197,  199,  211,  223,  227,
     229,  233,  239,  241,  251,  257,  263,  269,  271,  277,  281,  283,  293,  307,  311,  313,
     317,  331,  337,  347,  349,  353,  359,  367,  373,  379,  383,  389,  397,  401,  409,  419,
     421,  431,  433,  439,  443,  449,  457,  461,  463,  467,  479,  487,  491,  499,  503,  509,
     521,  523,  541,  547,  557,  563,  569,  571,  577,  587,  593,  599,  601,  607,  613,  617,
     619,  631,  641,  643,  647,  653,  659,  661,  673,  677,  683,  691,  701,  709,  719,  727,
     733,  739,  743,  751,  757,  761,  769,  773,  787,  797,  809,  811,  821,  823,  827,  829,
     839,  853,  857,  859,  863,  877,  881,  883,  887,  907,  911,  919,  929,  937,  941,  947,
     953,  967,  971,  977,  983,  991,  997, 1009, 1013, 1019, 1021, 1031, 1033, 1039, 1049, 1051,
    1061, 1063, 1069, 1087, 1091, 1093, 1097, 1103, 1109, 1117, 1123, 1129, 1151, 1153, 1163, 1171,
    1181, 1187, 1193, 1201, 1213, 1217, 1223, 1229, 1231, 1237, 1249, 1259, 1277, 1279, 1283, 1289,
    1291, 1297, 1301, 1303, 1307, 1319, 1321, 1327, 1361, 1367, 1373, 1381, 1399, 1409, 1423, 1427,
    1429, 1433, 1439, 1447, 1451, 1453, 1459, 1471, 1481, 1483, 1487, 1489, 1493, 1499, 1511, 1523,
    1531, 1543, 1549, 1553, 1559, 1567, 1571, 1579, 1583, 1597, 1601, 1607, 1609, 1613, 1619, 1621,
)

# Standard AES S-box (vérifiée à l'adresse 0x008AD530 dans work/code.bin YKW3)
_SBOX = (
    0x63, 0x7C, 0x77, 0x7B, 0xF2, 0x6B, 0x6F, 0xC5, 0x30, 0x01, 0x67, 0x2B, 0xFE, 0xD7, 0xAB, 0x76,
    0xCA, 0x82, 0xC9, 0x7D, 0xFA, 0x59, 0x47, 0xF0, 0xAD, 0xD4, 0xA2, 0xAF, 0x9C, 0xA4, 0x72, 0xC0,
    0xB7, 0xFD, 0x93, 0x26, 0x36, 0x3F, 0xF7, 0xCC, 0x34, 0xA5, 0xE5, 0xF1, 0x71, 0xD8, 0x31, 0x15,
    0x04, 0xC7, 0x23, 0xC3, 0x18, 0x96, 0x05, 0x9A, 0x07, 0x12, 0x80, 0xE2, 0xEB, 0x27, 0xB2, 0x75,
    0x09, 0x83, 0x2C, 0x1A, 0x1B, 0x6E, 0x5A, 0xA0, 0x52, 0x3B, 0xD6, 0xB3, 0x29, 0xE3, 0x2F, 0x84,
    0x53, 0xD1, 0x00, 0xED, 0x20, 0xFC, 0xB1, 0x5B, 0x6A, 0xCB, 0xBE, 0x39, 0x4A, 0x4C, 0x58, 0xCF,
    0xD0, 0xEF, 0xAA, 0xFB, 0x43, 0x4D, 0x33, 0x85, 0x45, 0xF9, 0x02, 0x7F, 0x50, 0x3C, 0x9F, 0xA8,
    0x51, 0xA3, 0x40, 0x8F, 0x92, 0x9D, 0x38, 0xF5, 0xBC, 0xB6, 0xDA, 0x21, 0x10, 0xFF, 0xF3, 0xD2,
    0xCD, 0x0C, 0x13, 0xEC, 0x5F, 0x97, 0x44, 0x17, 0xC4, 0xA7, 0x7E, 0x3D, 0x64, 0x5D, 0x19, 0x73,
    0x60, 0x81, 0x4F, 0xDC, 0x22, 0x2A, 0x90, 0x88, 0x46, 0xEE, 0xB8, 0x14, 0xDE, 0x5E, 0x0B, 0xDB,
    0xE0, 0x32, 0x3A, 0x0A, 0x49, 0x06, 0x24, 0x5C, 0xC2, 0xD3, 0xAC, 0x62, 0x91, 0x95, 0xE4, 0x79,
    0xE7, 0xC8, 0x37, 0x6D, 0x8D, 0xD5, 0x4E, 0xA9, 0x6C, 0x56, 0xF4, 0xEA, 0x65, 0x7A, 0xAE, 0x08,
    0xBA, 0x78, 0x25, 0x2E, 0x1C, 0xA6, 0xB4, 0xC6, 0xE8, 0xDD, 0x74, 0x1F, 0x4B, 0xBD, 0x8B, 0x8A,
    0x70, 0x3E, 0xB5, 0x66, 0x48, 0x03, 0xF6, 0x0E, 0x61, 0x35, 0x57, 0xB9, 0x86, 0xC1, 0x1D, 0x9E,
    0xE1, 0xF8, 0x98, 0x11, 0x69, 0xD9, 0x8E, 0x94, 0x9B, 0x1E, 0x87, 0xE9, 0xCE, 0x55, 0x28, 0xDF,
    0x8C, 0xA1, 0x89, 0x0D, 0xBF, 0xE6, 0x42, 0x68, 0x41, 0x99, 0x2D, 0x0F, 0xB0, 0x54, 0xBB, 0x16,
)
_RCON = (0x01, 0x02, 0x04, 0x08, 0x10, 0x20, 0x40, 0x80, 0x1B, 0x36)


class YWCipher:
    """Flux XOR symétrique `YWCipher` vérifié sur `head.yw` YKW3 (`CTR-P-ALZP`)."""

    def __init__(self, seed: int, rounds: int = 0x1000) -> None:
        st = [0x6C078966, 0xDD5254A5, 0xB9523B81, 0x03DF95B3]
        if seed != 0:
            s = seed & 0xFFFFFFFF
            for i in range(3):
                s ^= s >> 30
                s = (s * 0x6C078965) & 0xFFFFFFFF
                s = (s + 1 + i) & 0xFFFFFFFF
                st[i] = s
        tbl = list(range(0x100))
        for _ in range(rounds):
            x, y = st[0], st[3]
            st[0], st[1], st[2] = st[1], st[2], st[3]
            x ^= (x << 11) & 0xFFFFFFFF
            x ^= x >> 8
            y ^= y >> 19
            st[3] = x ^ y
            r = st[3] % 0x10000
            a, b = r & 0xFF, (r >> 8) & 0xFF
            if a != b:
                ia, ib = tbl[a], tbl[b]
                tbl[ia], tbl[ib] = tbl[ib], tbl[ia]
        self.table = tbl

    def apply(self, data: bytes) -> bytes:
        out = bytearray(len(data))
        step = 0
        for i, byte in enumerate(data):
            if (i & 0xFF) == 0:
                step = ODD_PRIMES[self.table[(i >> 8) & 0xFF]]
            out[i] = byte ^ self.table[(step * ((i & 0xFF) + 1)) & 0xFF]
        return bytes(out)


def decrypt_head_yw(buf: bytes) -> bytes:
    """Vérifie le CRC-32 du corps chiffré de `head.yw` et le déchiffre via `YWCipher`."""
    if len(buf) < 12:
        raise ValueError("head.yw buffer too short (< 12 bytes)")
    body = buf[:-8]
    crc_exp, seed = struct.unpack_from("<II", buf, len(buf) - 8)
    crc_got = crc32_ieee(body)
    if crc_got != crc_exp:
        raise ValueError(f"head.yw CRC-32 mismatch: 0x{crc_got:08X} != 0x{crc_exp:08X}")
    return YWCipher(seed).apply(body)


def encrypt_head_yw(plain: bytes, seed: int) -> bytes:
    """Chiffre un corps `head.yw` via `YWCipher` et ajoute le pied `(crc32_enc, seed)`."""
    body = YWCipher(seed).apply(plain)
    return body + struct.pack("<II", crc32_ieee(body), seed & 0xFFFFFFFF)


def _xtime(a: int) -> int:
    return ((a << 1) ^ 0x1B) & 0xFF if a & 0x80 else (a << 1) & 0xFF


def aes128_expand_key(key: bytes) -> list[bytes]:
    """Expansion AES-128 -> 11 clés rondes de 16 octets (44 mots)."""
    if len(key) != 16:
        raise ValueError("AES-128 key must be 16 bytes")
    w = [list(key[i : i + 4]) for i in range(0, 16, 4)]
    for i in range(4, 44):
        temp = list(w[i - 1])
        if i % 4 == 0:
            temp = [_SBOX[temp[(j + 1) % 4]] for j in range(4)]
            temp[0] ^= _RCON[(i // 4) - 1]
        w.append([w[i - 4][j] ^ temp[j] for j in range(4)])
    return [bytes(sum(w[r * 4 : r * 4 + 4], [])) for r in range(11)]


def aes128_encrypt_block(block: bytes, round_keys: list[bytes]) -> bytes:
    """Chiffrement d'un bloc AES-128 de 16 octets (FIPS 197)."""
    if len(block) != 16:
        raise ValueError("AES block must be 16 bytes")
    s = [block[i] ^ round_keys[0][i] for i in range(16)]
    for r in range(1, 11):
        s = [_SBOX[b] for b in s]
        s = [
            s[0], s[5], s[10], s[15],
            s[4], s[9], s[14], s[3],
            s[8], s[13], s[2], s[7],
            s[12], s[1], s[6], s[11],
        ]
        if r < 10:
            out = [0] * 16
            for c in range(4):
                a0, a1, a2, a3 = s[c * 4 : c * 4 + 4]
                t = a0 ^ a1 ^ a2 ^ a3
                out[c * 4 + 0] = a0 ^ t ^ _xtime(a0 ^ a1)
                out[c * 4 + 1] = a1 ^ t ^ _xtime(a1 ^ a2)
                out[c * 4 + 2] = a2 ^ t ^ _xtime(a2 ^ a3)
                out[c * 4 + 3] = a3 ^ t ^ _xtime(a3 ^ a0)
            s = out
        rk = round_keys[r]
        s = [s[i] ^ rk[i] for i in range(16)]
    return bytes(s)


def aes128_ctr_xor(data: bytes, key: bytes, nonce: bytes) -> bytes:
    """Applique un flux AES-128-CTR (symétrique chiffrement/déchiffrement)."""
    if len(nonce) > 15:
        raise ValueError("nonce must be <= 15 bytes")
    rks = aes128_expand_key(key)
    out = bytearray(len(data))
    ctr_len = 16 - len(nonce)
    for blk_idx in range((len(data) + 15) // 16):
        ctr_bytes = (blk_idx + 1).to_bytes(ctr_len, "big")
        ks = aes128_encrypt_block(nonce + ctr_bytes, rks)
        off = blk_idx * 16
        chunk = data[off : off + 16]
        for j, b in enumerate(chunk):
            out[off + j] = b ^ ks[j]
    return bytes(out)


def aes128_ccm_decrypt(key: bytes, nonce: bytes, mac: bytes, ciphertext: bytes) -> bytes:
    """Déchiffre et authentifie un flux AES-128-CCM (RFC 3610, L=15-len(nonce), AAD=vide, vérifié @ 0x00352FE8)."""
    if len(nonce) != 12 or len(mac) != 16:
        raise ValueError("YKW3 AES-128-CCM requires 12-byte nonce and 16-byte MAC")
    rks = aes128_expand_key(key)
    L = 3
    M = 16
    s0 = aes128_encrypt_block(bytes([L - 1]) + nonce + (0).to_bytes(L, "big"), rks)
    t_expected = bytes(a ^ b for a, b in zip(mac, s0))
    pt = bytearray(len(ciphertext))
    for i in range(0, len(ciphertext), 16):
        ai = bytes([L - 1]) + nonce + ((i // 16) + 1).to_bytes(L, "big")
        si = aes128_encrypt_block(ai, rks)
        chunk = ciphertext[i : i + 16]
        for j, b in enumerate(chunk):
            pt[i + j] = b ^ si[j]
    flags = (((M - 2) // 2) << 3) | (L - 1)
    x = aes128_encrypt_block(bytes([flags]) + nonce + len(pt).to_bytes(L, "big"), rks)
    for i in range(0, len(pt), 16):
        blk = bytes(pt[i : i + 16]).ljust(16, b"\x00")
        x = aes128_encrypt_block(bytes(a ^ b for a, b in zip(x, blk)), rks)
    if x != t_expected:
        raise ValueError("AES-128-CCM MAC verification failed")
    return bytes(pt)


def aes128_ccm_encrypt(key: bytes, nonce: bytes, plaintext: bytes) -> tuple[bytes, bytes]:
    """Chiffre en AES-128-CCM (RFC 3610, L=3, M=16, AAD=vide, vérifié @ 0x00353098) -> `(mac, ciphertext)`."""
    if len(nonce) != 12:
        raise ValueError("YKW3 AES-128-CCM requires 12-byte nonce")
    rks = aes128_expand_key(key)
    L = 3
    M = 16
    flags = (((M - 2) // 2) << 3) | (L - 1)
    x = aes128_encrypt_block(bytes([flags]) + nonce + len(plaintext).to_bytes(L, "big"), rks)
    for i in range(0, len(plaintext), 16):
        blk = plaintext[i : i + 16].ljust(16, b"\x00")
        x = aes128_encrypt_block(bytes(a ^ b for a, b in zip(x, blk)), rks)
    s0 = aes128_encrypt_block(bytes([L - 1]) + nonce + (0).to_bytes(L, "big"), rks)
    mac = bytes(a ^ b for a, b in zip(x, s0))
    ct = bytearray(len(plaintext))
    for i in range(0, len(plaintext), 16):
        ai = bytes([L - 1]) + nonce + ((i // 16) + 1).to_bytes(L, "big")
        si = aes128_encrypt_block(ai, rks)
        chunk = plaintext[i : i + 16]
        for j, b in enumerate(chunk):
            ct[i + j] = b ^ si[j]
    return mac, bytes(ct)


def derive_game_yw_key(head_plain: bytes) -> bytes:
    """Dérive la clé AES-128 (16 o) de `game%d.yw` depuis `head.yw` déchiffré (`0x007615E0..0x00761660`)."""
    if len(head_plain) < 0x78:
        raise ValueError("decrypted head.yw too short")
    w0 = struct.unpack_from("<I", head_plain, 0x0C)[0]
    slot_idx = struct.unpack_from("<I", head_plain, 0x10)[0]
    slot = slot_idx - 1 if slot_idx != 0 else 0
    slot_base = 0x20 + slot * 0xA8
    w2 = struct.unpack_from("<I", head_plain, slot_base + 0x38)[0]
    warmup = sum(struct.unpack_from("<6I", head_plain, slot_base + 0x40)) & 0xFF
    seed = w0 ^ w2
    st = [0x6C078966, 0xDD5254A5, 0xB9523B81, 0x03DF95B3]
    if seed != 0:
        x = seed & 0xFFFFFFFF
        for i in range(3):
            x = (((x ^ (x >> 30)) * 0x6C078965) + (i + 1)) & 0xFFFFFFFF
            st[i] = x

    def _step() -> int:
        t = st[0] ^ ((st[0] << 11) & 0xFFFFFFFF)
        t ^= t >> 8
        w = st[3] ^ (st[3] >> 19) ^ t
        st[0], st[1], st[2], st[3] = st[1], st[2], st[3], w
        return w

    for _ in range(warmup):
        _step()
    return bytes(_step() % 256 for _ in range(16))


def decrypt_game_yw(game_buf: bytes, head_plain: bytes) -> bytes:
    """Déchiffre `game%d.yw` (AES-128-CCM `0x00352FE8` + CRC-32 + `YWCipher` `0x00213E64`)."""
    if len(game_buf) < 0x2C:
        raise ValueError("game.yw buffer too short")
    key = derive_game_yw_key(head_plain)
    inner_enc = aes128_ccm_decrypt(key, game_buf[0:12], game_buf[16:32], game_buf[32:])
    return decrypt_head_yw(inner_enc)


def parse_save_sections(plain: bytes) -> list[dict[str, int | bool]]:
    """Parse l'arbre complet des sections `0xFFFE` de `game%d.yw` déchiffré."""
    pos = 0
    depth = 0
    sections: list[dict[str, int | bool]] = []
    while pos + 4 <= len(plain):
        magic = struct.unpack_from("<H", plain, pos)[0]
        if magic == 0xFEFF:
            depth = max(0, depth - 1)
            pos += 4
            continue
        if magic != 0xFFFE:
            raise ValueError(f"Unexpected save section magic 0x{magic:04X} at 0x{pos:X}")
        tag = struct.unpack_from("<H", plain, pos + 2)[0]
        if tag == 0xFFFF:
            depth = max(0, depth - 1)
            pos += 4
            continue
        w1 = struct.unpack_from("<I", plain, pos + 4)[0]
        sid = w1 & 0xFF
        size = w1 >> 8
        is_container = pos + 10 <= len(plain) and struct.unpack_from("<H", plain, pos + 8)[0] == 0xFFFE
        sections.append(
            {
                "depth": depth,
                "offset": pos,
                "id": sid,
                "tag": tag,
                "size": size,
                "is_container": is_container,
            }
        )
        if is_container:
            depth += 1
            pos += 8
        else:
            pos = pos + 8 + size + 4
    return sections


def crc32_ieee(data: bytes) -> int:
    """CRC-32 IEEE (`0xEDB88320`, vérifié dans `.code` YKW3)."""
    return zlib.crc32(data) & 0xFFFFFFFF


def inspect_save_header(buf: bytes) -> dict[str, int]:
    """Lit les 16 premiers octets d'un fichier de sauvegarde générique (lecture seule)."""
    if len(buf) < 16:
        raise ValueError("save buffer too short (< 16 bytes)")
    w0, w1, w2, w3 = struct.unpack_from("<4I", buf, 0)
    return {
        "size": len(buf),
        "word0": w0,
        "word1": w1,
        "word2": w2,
        "word3": w3,
        "crc32": crc32_ieee(buf),
    }


def _read_cstr_utf8(buf: bytes, off: int, max_len: int = 24) -> str:
    chunk = buf[off : off + max_len]
    nul = chunk.find(b"\x00")
    if nul >= 0:
        chunk = chunk[:nul]
    return chunk.decode("utf-8", errors="replace")


def parse_head_slots(head_plain: bytes) -> dict[str, Any]:
    """Décode les champs vérifiés de `head.yw` déchiffré (`slot_idx @ 0x10`, noms UTF-8 `0x20` & `0x38`)."""
    if len(head_plain) < 0xA8:
        raise ValueError("head_plain too short (< 0xA8 bytes)")
    w0 = struct.unpack_from("<I", head_plain, 0x0C)[0]
    slot_idx = struct.unpack_from("<I", head_plain, 0x10)[0]
    s = slot_idx - 1 if slot_idx != 0 else 0
    base = 0x20 + s * 0xA8
    return {
        "header_seed_word": w0,
        "active_slot": slot_idx,
        "protagonist_1": _read_cstr_utf8(head_plain, base, 24),
        "protagonist_2": _read_cstr_utf8(head_plain, base + 0x18, 24),
        "slot_seed_word": struct.unpack_from("<I", head_plain, base + 0x38)[0],
    }


def get_section_payload(plain: bytes, sections: list[dict[str, int | bool]], section_id: int) -> bytes | None:
    """Retourne les octets utiles d'une section `0xFFFE` donnée par son `id`."""
    for s in sections:
        if int(s["id"]) == section_id:
            off = int(s["offset"]) + 8
            sz = int(s["size"])
            return plain[off : off + sz]
    return None


def parse_inventory_section(payload: bytes) -> list[dict[str, int]]:
    """Décode les entrées non nulles (pas `12` o : `u16 flags, u16 qty, u32 item_crc32, u32 extra`)."""
    if len(payload) % 12 != 0:
        raise ValueError(f"Inventory payload size {len(payload)} is not a multiple of 12")
    out: list[dict[str, int]] = []
    for idx in range(len(payload) // 12):
        flags, qty, item_crc, extra = struct.unpack_from("<HHII", payload, idx * 12)
        if item_crc != 0 or qty != 0:
            out.append({"slot": idx, "flags": flags, "qty": qty, "item_crc32": item_crc, "extra": extra})
    return out


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Inspecteur et déchiffreur de sauvegardes Yo-kai Watch 3 (head.yw / game%d.yw)")
    sub = p.add_subparsers(dest="cmd", required=True)

    p_insp = sub.add_parser("inspect", help="Déchiffre en mémoire et résume head.yw (+ optionnellement game1.yw)")
    p_insp.add_argument("head", type=Path)
    p_insp.add_argument("game", type=Path, nargs="?", default=None)
    p_insp.add_argument("--json", action="store_true")

    p_dec = sub.add_parser("decrypt", help="Déchiffre head.yw ou game1.yw vers un fichier local (hors dépôt Git)")
    p_dec.add_argument("--head", required=True, type=Path)
    p_dec.add_argument("--game", type=Path, default=None)
    p_dec.add_argument("-o", "--output", required=True, type=Path)
    return p


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    if args.cmd == "inspect":
        head_plain = decrypt_head_yw(args.head.read_bytes())
        result: dict[str, Any] = {"head": parse_head_slots(head_plain), "head_plain_bytes": len(head_plain)}
        if args.game is not None:
            game_plain = decrypt_game_yw(args.game.read_bytes(), head_plain)
            secs = parse_save_sections(game_plain)
            inv_counts: dict[str, int] = {}
            for sid in (0x04, 0x05, 0x06, 0x13, 0x19, 0x1A, 0x1B, 0x1C):
                pl = get_section_payload(game_plain, secs, sid)
                if pl is not None and len(pl) % 12 == 0:
                    inv_counts[f"0x{sid:02X}"] = len(parse_inventory_section(pl))
            result["game"] = {
                "plain_bytes": len(game_plain),
                "section_count": len(secs),
                "sections": [
                    {"id": f"0x{int(s['id']):02X}", "offset": int(s["offset"]), "size": int(s["size"]), "container": bool(s["is_container"])}
                    for s in secs
                ],
                "non_empty_inventory_slots": inv_counts,
            }
        if args.json:
            print(json.dumps(result, indent=2, ensure_ascii=False))
        else:
            h = result["head"]
            print(f"head.yw: slot={h['active_slot']} p1={h['protagonist_1']!r} p2={h['protagonist_2']!r} ({result['head_plain_bytes']} B)")
            if "game" in result:
                g = result["game"]
                print(f"game.yw: {g['plain_bytes']} B, {g['section_count']} sections 0xFFFE, non-empty inv={g['non_empty_inventory_slots']}")
        return 0

    if args.cmd == "decrypt":
        head_plain = decrypt_head_yw(args.head.read_bytes())
        out_bytes = decrypt_game_yw(args.game.read_bytes(), head_plain) if args.game is not None else head_plain
        args.output.write_bytes(out_bytes)
        print(f"Wrote {len(out_bytes)} bytes to {args.output}")
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
