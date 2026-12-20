"""Implémentations bit-à-bit des PRNG vérifiés dans `.code` de Yo-kai Watch 3 (EU).

Preuves dans `work/code.bin` (`CTR-P-ALZP`, base ARM32 `0x00100000`) :
- `Lcg` (Numerical Recipes) : fonction `0x0017DEE0`, état global `.data` `0x00912D74`,
  multiplicateur `0x0019660D` (`0x0017DF04`), incrément `0x3C6EF35F` (`0x0017DF08`),
  sortie `state >> 16`.
- `Xorshift128` global : état `.bss` `0x00930CF4` (4×uint32) :
  - `next_u32` : `0x00123240` (shifts `11, 8, 19`)
  - `next_float_scaled(scale)` : `0x00143258` (`(u24) * (1.0/16777215.0) * scale`, const `0x33800001` @ `0x001432A8`)
  - `next_float_range(lo, hi)` : `0x001B4704`
- `Xorshift128` instance (`obj` en `r0`) :
  - `seed(obj, s)` : `0x00758D28..0x00758D74` (`s[i] = 0x6C078965 * (s[i-1] ^ (s[i-1] >> 30)) + i`)
  - `next_u32(obj)` : `0x00758D7C`
  - `next_float_range(obj, lo, hi)` : `0x00779C20`
- `Mt19937` (init Knuth `69069 = 0x10DCD`, twist `0x9908B0DF`, fallback seed `0x1105`) :
  - init : `0x002B1AA0` (`n = 624 = 0x270`, constantes `0x002B1B64..0x002B1B6C`).

Python 3.10+ stdlib uniquement.
"""

from __future__ import annotations

import struct

U32 = 0xFFFFFFFF

LCG_MULT = 0x0019660D
LCG_INC = 0x3C6EF35F
LCG_STATE_ADDR = 0x00912D74

XS128_GLOBAL_STATE_ADDR = 0x00930CF4
XS128_SEED_MULT = 0x6C078965
XS128_F24_CONST = struct.unpack("<f", struct.pack("<I", 0x33800001))[0]

MT_N = 624
MT_M = 397
MT_MATRIX_A = 0x9908B0DF
MT_INIT_MULT = 0x10DCD  # 69069 (Knuth)
MT_FALLBACK_SEED = 0x1105  # 4357


class Lcg:
    """LCG 32-bit exact (`0x0017DEE0`), état initial `0x00912D74`."""

    def __init__(self, seed: int = 0) -> None:
        self.state = seed & U32

    def next_u32(self) -> int:
        self.state = (self.state * LCG_MULT + LCG_INC) & U32
        return self.state

    def next_u16(self) -> int:
        return self.next_u32() >> 16

    def next_range(self, bound: int) -> int:
        if bound <= 0:
            raise ValueError("bound must be > 0")
        return self.next_u16() % bound


class Xorshift128:
    """Xorshift128 exact (`0x00123240` / `0x00758D7C`), shifts `(11, 8, 19)`."""

    def __init__(self, s0: int, s1: int, s2: int, s3: int) -> None:
        self.state = [s0 & U32, s1 & U32, s2 & U32, s3 & U32]

    @classmethod
    def from_seed(cls, seed: int) -> "Xorshift128":
        """Initialisation exacte de `0x00758D28..0x00758D6C` (constante `0x6C078965`)."""
        cur = seed & U32
        words: list[int] = []
        for i in range(1, 5):
            cur = ((cur ^ (cur >> 30)) * XS128_SEED_MULT + i) & U32
            words.append(cur)
        return cls(*words)

    def next_u32(self) -> int:
        x, y, z, w = self.state
        t = (x ^ ((x << 11) & U32)) & U32
        t = (t ^ (t >> 8)) & U32
        new_w = ((w ^ (w >> 19)) ^ t) & U32
        self.state = [y, z, w, new_w]
        return new_w

    def next_float_scaled(self, scale: float = 1.0) -> float:
        """Équivalent exact de `0x00143258` : `(u24) * 0x33800001 * scale` (float32)."""
        u24 = self.next_u32() & 0x00FFFFFF
        f = struct.unpack("<f", struct.pack("<f", float(u24) * XS128_F24_CONST))[0]
        return struct.unpack("<f", struct.pack("<f", f * scale))[0]

    def next_float_range(self, lo: float, hi: float) -> float:
        """Équivalent exact de `0x001B4704` / `0x00779C20`."""
        if lo >= hi:
            return 0.0
        u24 = self.next_u32() & 0x00FFFFFF
        f = float(u24) * XS128_F24_CONST
        return lo + f * (hi - lo)


class Mt19937:
    """MT19937 initialisé comme `0x002B1AA0` (`s[i] = (s[i-1] * 69069) & 0xFFFFFFFF`)."""

    def __init__(self, seed: int = MT_FALLBACK_SEED) -> None:
        s = seed & U32
        if s == 0:
            s = MT_FALLBACK_SEED
        self.mt = [0] * MT_N
        self.mt[0] = s
        for i in range(1, MT_N):
            self.mt[i] = (self.mt[i - 1] * MT_INIT_MULT) & U32
        self.index = MT_N

    def _twist(self) -> None:
        for i in range(MT_N):
            y = (self.mt[i] & 0x80000000) | (self.mt[(i + 1) % MT_N] & 0x7FFFFFFF)
            val = self.mt[(i + MT_M) % MT_N] ^ (y >> 1)
            if y & 1:
                val ^= MT_MATRIX_A
            self.mt[i] = val & U32
        self.index = 0

    def next_u32(self) -> int:
        if self.index >= MT_N:
            self._twist()
        y = self.mt[self.index]
        self.index += 1
        y ^= y >> 11
        y ^= (y << 7) & 0x9D2C5680
        y ^= (y << 15) & 0xEFC60000
        y ^= y >> 18
        return y & U32
