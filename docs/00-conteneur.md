# 00 — Conteneur `.3ds`, NCSD, NCCH, ExHeader, ExeFS & `.code`

Cible vérifiée : **Yo-kai Watch 3 (Europe)** — `Yo-Kai Watch 3 (Europe) (En,Fr,De,Es,It).3ds`  
Taille : `4 294 967 296` o (`0x100000000` o) — SHA-256 : `A886B1133D387DCDA400F36572A8BC6AB7C25C6DE253B9FC72F891769EDA1994`.

## 1. En-tête NCSD (`0x100`)

| Champ | Offset fichier | Valeur |
|---|---|---|
| Magic | `0x100` | `NCSD` (`4E 43 53 44`) |
| Media Size | `0x104` | `0x00800000` unités (`4 294 967 296` o) |
| Media ID | `0x108` | `00040000001D6800` |
| Partitions actives | `0x120..0x15F` | `0, 1, 6, 7` (slots `2..5` à zéro) |
| Fin média utilisé | — | `0xD6B64000` (`3 602 268 160` o) |

## 2. Partitions NCCH & état de chiffrement (`NCCH+0x18F`)

| Partition | ID | Offset abs. | Taille | Flags `NCCH+0x188..0x18F` | État |
|---|---|---|---|---|---|
| 0 (CXI) | `00040000001D6800` | `0x00004000` | `0xD33A5000` | `0000000001030004` | **Déchiffrée** (`NoCrypto=True`, `FixedKey=False`) |
| 1 (Manuel) | `00050000001D6800` | `0xD33A9000` | `0x00550000` | `0000000001090004` | **Déchiffrée** |
| 6 (N3DS Update) | `2C800000201D6800` | `0xD38F9000` | `0x00B5F000` | `0000000001150004` | **Déchiffrée** |
| 7 (Update) | `2C800000001D6800` | `0xD4458000` | `0x0270C000` | `0000000001050004` | **Déchiffrée** |

### Sous-régions Partition 0 (`base = 0x4000`)

- **Product Code** (`0x4150` / `NCCH0+0x150`) : **`CTR-P-ALZP`**
- **Title ID / Program ID** (`0x4108` / `0x4118`) : **`00040000001D6800`**
- **ExHeader** : `0x00004200` (`0x400` o)
- **Logo** : `0x00004A00` (`0x2000` o)
- **Plain Region** : `0x00006A00` (`0x400` o)
- **ExeFS** : `0x00006E00` (`0x4FD800` o)
- **RomFS** : `0x00505000` (`0xD2EA4000` o)

## 3. ExHeader (`0x4200`) & `.code` LZSS ARM32 (`0x00100000`)

- Nom d'application (`0x4200`) : `yw3`
- `CompressExefsCode` (`0x420D` / `ExHeader+0x0D`) : `0x01` (reverse-LZSS actif)
- `Stack Size` (`0x421C`) : `0x6000` (`24 576` o)
- `BSS Size` (`0x423C`) : `0x5200C` (`335 884` o)
- `Save Data Size` (`0x43C0`) : `0x80000` (`524 288` o / 512 KiB)
- `ExtData ID` (`0x4420`) : `0x0000000000000000`

| Segment | VAddr | Taille code | Pages | Alloc (`pages × 0x1000`) |
|---|---|---|---|---|
| `.text` | `0x00100000` | `0x792730` | `0x793` | `0x793000` (`7 942 144` o) |
| `.ro` | `0x00893000` | `0x06AC60` | `0x06B` | `0x06B000` (`438 272` o) |
| `.data` | `0x008FE000` | `0x029250` | `0x02A` | `0x02A000` (`172 032` o) |
| **Total** | `0x00100000..0x00928000` | `0x8265E0` | `0x828` | **`0x828000` (`8 552 448` o)** |

- `.code` compressé (`0x7000`, `4 912 340` o, SHA-256 ExeFS : `D121719E688BF6F1D496D1BF7E30563CC6DDC46D5CD0A294A39DBB0A8BF9218D`).
- `.code` décompressé par [`tools/lzss.py`](../tools/lzss.py) : `8 552 448` o (`0x828000`), **0 octet d'écart** avec `ctrtool.exe --exefsdir`, SHA-256 : `DA2C294E22EC692306C1C5837FB019520BF9202163A75D4EC4B96B011083D8B0`.
- Alignement ARM32 vérifié sous Rizin (`-a arm -b 32 -m 0x00100000`) :
  - `0x00100000` : `bl 0x100024` (CRT0 BSS init : `0x0097925C - 0x00927250 == 0x5200C == ExHeader.bss_size`).
  - `0x008A77A7` (offset fichier `0x7A77A7`) : `"sdmyw3:/yw3_sys"`.

## 4. Portée linguistique prouvée (`CTR-P-ALZP`)

- Chaînes codées en dur dans `work/code.bin` (aucune référence à `yw_lg_fr`, `de`, `es` ni `it`) :
  - `0x00105504` : `"snd/product/yw_sound_en.bcsar"`
  - `0x00105530` : `"yw_lg_en"`
  - `0x00105540` : `"rom:/yw_a.fa"`
- En-tête **SMDH** (`ctrtool_out/exefs/icon.bin`, `14 016` o) :
  - `region_lockout @0x2018` = `0x0000000C` (`0x04 | 0x08` = **Europe + Australie**).
  - `title[0]` = `'妖怪ウォッチ３スキヤキ'` (base de code *Yo-kai Watch 3 Sukiyaki*), `title[1..5,8..10]` = `'Yo-kai Watch 3'`.
- **Conclusion vérifiée** : `CTR-P-ALZP` est le SKU européen **en anglais uniquement** (la mention `(En,Fr,De,Es,It)` provient de la nomenclature d'archivage No-Intro, pas du contenu interne de ce `.3ds`).
- Preuve d'entropie REA (`inspect_byte_entropy`, Evidence ID `ev_86b3c2b36c9df94453a26fdf3a02284c448b5dabbb6bd840184eeb4978dd054e`) : entropie globale de `code.bin` = `6.2047` (code ARM32 non chiffré, plage basse entropie `0x7FE000..0x806000`).
