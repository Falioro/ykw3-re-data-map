# 08 — PRNG vérifiés & Crank-a-kai (`capsule_*`)

Outils : [`tools/rng.py`](../tools/rng.py), [`tools/capsule.py`](../tools/capsule.py).  
Adresses : [`data/addresses.yml`](../data/addresses.yml) (section `prng`).

## 1. PRNG vérifiés dans `work/code.bin` (`CTR-P-ALZP`)

### A. LCG global (`0x0017DEE0`)
```asm
0x0017DEE0  ldr r1, [0x0017DF00]   ; &state = 0x00912D74 (.data)
0x0017DEE4  ldr r3, [0x0017DF04]   ; 0x0019660D
0x0017DEE8  ldr r2, [0x0017DF08]   ; 0x3C6EF35F
0x0017DEEC  ldr r0, [r1]
0x0017DEF0  mla r2, r0, r3, r2     ; state = (state * 0x0019660D + 0x3C6EF35F) & 0xFFFFFFFF
0x0017DEF4  str r2, [r1]
0x0017DEF8  lsr r0, r2, #16        ; return state >> 16
0x0017DEFC  bx  lr
```

### B. Xorshift128 global (état `.bss` @ `0x00930CF4`, `4 × uint32`)
- `next_u32` (`0x00123240`) : shifts `(11, 8, 19)`.
- `next_float_scaled(s0)` (`0x00143258`) : `(u24) × 0x33800001 (@0x001432A8 = 1/16777215) × s0`.
- `next_float_range(s0, s1)` (`0x001B4704`) : projette `(u24)` sur `[s0, s1]`.

### C. Xorshift128 par instance (`r0` = pointeur objet)
- `seed(obj, s)` (`0x00758D28..0x00758D74`) : `s[i] = (s[i-1] ^ (s[i-1] >> 30)) × 0x6C078965 + i` (`i = 1..4`).
- `next_u32(obj)` (`0x00758D7C`) et `next_float_range(obj, s0, s1)` (`0x00779C20`).

### D. MT19937 (`0x002B1AA0`)
- Taille état : `624` mots (`0x270`), multiplicateur Knuth `0x10DCD` (`69069`, @ `0x002B1B68`), constante twist `0x9908B0DF` (@ `0x002B1B64`), graine de secours `0x1105` (`4357`, @ `0x002B1B6C`).

## 2. Crank-a-kai / Roue des Rêves (BBQ & Granval)

- `data/res/capsule/capsule_machine_config_0.02h.cfg.bin` (`8 448` o, `178` nœuds) : `CPSL_MACHINE_INFO` (`5×16=80`), `CPSL_MACHINE_INFO_DATA` (`147×48=7 056`), `CPSL_GET_AURA_DATA` (`6×20=120`), `CPSL_ROULETTE_PATTERN_INFO` (`4×112=448`).
- `data/res/capsule/capsule_prize_config_0.02h.cfg.bin` (`104 016` o, `3 563` nœuds) : `CPSL_PRIZE_TABLE_INFO` (`270×12=3 240`), `CPSL_PRIZE_TABLE_INFO_DATA` (`2 271×32=72 672`), `CPSL_PRIZE_INFO` (`449×48=21 552`), `CPSL_LOT_RANK_RATE_INFO_DATA` (`15×16=240`).
- Appels `BL` recensés dans `.text` : `lcg_next` (`4` sites : `0x164094`, `0x17455C`, `0x7A642C`, `0x7A6DB4`), `xs128_global_next` (`12+` sites dont `ywcipher_init` @ `0x00777234`), `xs128_inst_next` (`7` sites : `0x2F67D0`, `0x2F6B14`, `0x30DE88`, `0x316ABC`, `0x33659C`, `0x336AF0`, `0x342E1C`), `btl_rand_range` (`89` sites).
- `[à confirmer]` Correspondance exacte de chaque appel PRNG (LCG vs Xorshift128 vs MT19937) lors du tirage Crank-a-kai et de la réinitialisation quotidienne (nécessite trace dynamique Azahar).
